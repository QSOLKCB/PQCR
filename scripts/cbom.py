"""PQCR-201. Audit retained or transferred provider inventories without providers."""
import argparse
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr import cbom, profiles
from pqcr.archive import digest
from pqcr.excavation import CheckError, local_path, pinned_bytes, read_public
from pqcr.receipt import MAX_BYTES, canonical, check_id, require

INDEX_SHA = "d8fd0a35d104b9783a99a555426434b70399c85bd302aa0c6509b04e2f34dbf8"
LIVE = {"live-v1": ("archive-v1", "MATCH"), "live-v2": ("archive-v2", "MATCH"),
        "live-partial": ("archive-v2", "INCOMPLETE_OR_DIFFERENT")}


def summary(run):
    receipt = run["receipt"]
    return dict(run_id=receipt["run_id"], profile_id=run["profile_id"], status=run["status"],
                receipt_identity=receipt["receipt_identity"], cbom_sha256=receipt["cbom_sha256"],
                graph=run["cbom"]["derived"]["graph"], summary=run["summary"])


def check(records):
    folder = local_path(ROOT, "evidence/PQCR-201")
    names = sorted(set(cbom.HISTORY) | set(LIVE) | {"shared-openssl"})
    require({f.name for f in folder.iterdir()} == {n + ".json" for n in names} | {"SHA256SUMS"},
            "unexpected evidence inventory")
    index = pinned_bytes(folder, "SHA256SUMS", INDEX_SHA)
    files = {n: read_public(folder, n + ".json", MAX_BYTES) for n in names}
    require(index == "".join(f"{digest(raw)}  {name}.json\n" for name, raw in files.items()).encode(),
            "evidence digest mismatch")
    runs = []
    for name in cbom.HISTORY:
        expected = cbom.retained(records, name)
        require(canonical(expected) == files[name], "retained binding mismatch")
        runs.append(summary(expected))
    for name, (profile, status) in LIVE.items():
        run = cbom.verify(files[name], records)
        require((run["profile_id"], run["status"]) == (profile, status), "unexpected live result")
        runs.append(summary(run))
    require(len({r["run_id"] for r in runs}) == len(runs), "duplicate run ID")
    fixture = cbom.synthetic()
    require(files["shared-openssl"] == canonical(fixture), "shared backend fixture differs")
    return dict(schema="pqcr.cbom-audit.v1", canonicalization=profiles.FORMAT,
                providers="NOT_RUN", retained=len(cbom.HISTORY), live_records=len(LIVE),
                verified=len(runs), runs=runs, synthetic=fixture["derived"]["graph"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="audit the complete PQCR-201 evidence set")
    single = actions.add_parser("verify", help="audit one portable run against a trusted file digest")
    single.add_argument("file", type=Path)
    single.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        records = profiles.registry(ROOT / "profiles")
        if args.action == "check":
            print(json.dumps(check(records), indent=2))
            return 0
        check_id(args.sha256)
        require(not any(parent.is_symlink() for parent in args.file.parents), "linked directory")
        raw = read_public(args.file.parent, args.file.name, MAX_BYTES)
        require(digest(raw) == args.sha256, "wrong run digest")
        run = cbom.verify(raw, records)
        print(json.dumps(summary(run), indent=2))
        return int(run["status"] != "MATCH")
    except (OSError, CheckError):
        parser.exit(2, "PQCR-201 failed to verify inputs or identities\n")


if __name__ == "__main__":
    sys.exit(main())
