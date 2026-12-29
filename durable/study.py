"""PQCR-206. Verify the public handoff before importing any transferred helper."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4

ENTRY = "durable/study.py"
ROOT = Path(__file__).absolute().parents[1]
ZIP = "evidence/PQCR-202/PQCR-202-v1.zip"
FORMAT = "pqcr.jcs-subset.v1"
# This file is the separately pinned trust root. No paths come from a manifest.
PINS = {
    "LICENSE": "3f3d9e0024b1921b067d6f7f88deb4a60cbe7a78e76c64e3f1d7fc3b779b9d04",
    "durable/OPERATOR.md": "0d6227f7ee472713705acc3ef39df80808500caaea0e06a83d4c36ac09170acc",
    "scripts/package.py": "f09c280328484fa46d002a25a50ce6457da92da5ad5606fdcb5ad850af48128b",
    "kem/study.py": "5944d54235d9d366f9fd231cedc065d9d4162bd36585dce6f74da0ec923940b7",
    "kem/worker.py": "fe1d31b38205d2f9ebb226231b5d8ac26c67b23543e43baaf586ae8548b72ad5",
    "terrain/aarch64.txt": "4a692d79dbce6d9c98639b82955c00f4ad48c02c9f2be2095c983e588c75c2ff",
    "terrain/x86_64.txt": "12532594461e68005f39e11e9c789e925b081f9e62a701decf648e1eb7b369eb",
    "terrain/study.py": "d35c2a9a3b6fa5e0e9c8bc6cfaa61b273cc38a15dd3fe7b36daa33ddabc0c0d2",
    "terrain/live.py": "a7185c72ad6bff764e6d5ced25d06a6289af2d2b5a2ac1da458b4358473d599c",
    "evidence/PQCR-203/update.json": "9778969f97924af7d914354340e28fa349761d8907a56e490aa57693f1852128",
    "evidence/PQCR-202/PQCR-202-v1.zip": "0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07",
}
PROFILES = ("archive-v1", "archive-v2", "ML-KEM-768")
SENTINELS = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|PQCR_(?:SHARED_)?SECRET_SENTINEL"
                       rb"|github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{30,}")
ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError,
          RuntimeError, subprocess.SubprocessError, ImportError)


def require(ok):
    if not ok:
        raise ValueError("invalid transfer or record")


def digest(data):
    return sha256(data).hexdigest()


def plain(path):
    require(not path.is_symlink() and not any(p.is_symlink() for p in path.parents))


def read(path, limit=65536):
    plain(path)
    require(path.is_file())
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit and not SENTINELS.search(data))
    return data


def inventory(root, closed):
    expected = {Path(n) for n in PINS} | {Path(ENTRY)}
    if closed:
        directories = {parent for name in expected for parent in name.parents}
        for folder in directories:
            plain(root / folder)
            children = {p.name for p in (root / folder).iterdir()}
            require(children == {p.name for p in expected | directories
                                 if p != Path(".") and p.parent == folder})
    files = {name.as_posix(): read(root / name, 1 << 20) for name in sorted(expected)}
    require(all(digest(files[name]) == pin for name, pin in PINS.items()))
    require(files[ENTRY] == read(ROOT / ENTRY))
    return files


def stage(destination):
    plain(destination)
    files = inventory(ROOT, False)
    destination.mkdir(mode=0o700)
    for name, data in files.items():
        path = destination / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as stream:
            stream.write(data)
    require(inventory(destination, True) == files)
    return dict(files=len(files), coordinator_sha256=digest(files[ENTRY]), zip_sha256=PINS[ZIP])


def publish(path, data):
    plain(path)
    require(not path.resolve().is_relative_to(ROOT.resolve()))
    require(not SENTINELS.search(data) and len(data) <= 65536)
    with NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, path)


def setup(root):
    # Only reached after the complete, fixed handoff has been checked.
    sys.path.insert(0, str(ROOT))
    from terrain import study as terrain
    inventory_facts, reference = terrain.prepare(ROOT / ZIP, root)
    sys.path.insert(0, str(root / "src"))
    from pqcr import profiles
    registry = profiles.registry(root / "profiles", root)
    protocol = terrain.replay(root, registry, reference)
    return terrain, inventory_facts, reference, registry, protocol


def plan(names):
    selected = [name for name in PROFILES if name in names]
    require(type(names) is list and len(names) == len(selected))
    return selected


def build(context, run_id, actor, kind, host, selected, attempts, parent=None, reason=None):
    """Reconstruct all derived claims from validated observations and the pinned package."""
    from pqcr.receipt import canonical
    terrain, package, reference, registry, protocol = context
    require(re.fullmatch("[0-9a-f]{32}", run_id) and re.fullmatch("[A-Za-z0-9_-]{1,40}", actor))
    require(kind in ("AUTOMATION", "OPERATOR_DECLARED") and plan(selected) == selected)
    require(type(attempts) is dict and set(attempts) == set(selected))
    location = terrain.terrain(host)
    correction = None
    if parent is not None:
        pin, previous = parent
        require(reason in ("SETUP", "RECHECK") and previous["correction"] is None)
        require(previous["run_id"] != run_id and previous["operator"] == actor
                and previous["operator_kind"] == kind and previous["requested"] == selected)
        correction = dict(schema="pqcr.correction.v2", canonicalization=FORMAT,
                          parent_sha256=pin, parent_run_id=previous["run_id"], reason=reason)
    else:
        require(reason is None)

    rows, native = [], {}
    for name in selected:
        cases = [r for r in reference["rows"] if r["profile"] == name]
        raw = attempts[name]
        terrain.validate(name, raw, registry, cases, host)
        rows.extend(terrain.comparison(name, raw, cases))
        algorithm = name if name == terrain.KEM else "ML-DSA-65"
        baseline = reference["cbom"]["observed"]["providers"][algorithm]
        providers = raw.get("observation", {}).get("providers", {})
        native[name] = {}
        for role in "AB":
            info = providers.get(role)
            if info and name != terrain.KEM:
                info = info.get("observed")
            native[name][role] = (terrain.UNKNOWN if not isinstance(info, dict) else
                                  "SAME" if info["native_sha256"] == baseline[role]["native_sha256"]
                                  else "DIFFERENT")

    counts = Counter(row["classification"] for row in rows)
    require(len(rows) == len({r["id"] for r in rows}) == sum(
        n for name, n in zip(PROFILES, (20, 32, 24)) if name in selected))
    summary = {key: counts[key] for key in terrain.CATEGORIES}
    deviations = [r for r in rows if r["classification"] != terrain.MATCH]
    status = "MATCH" if selected else "AUDIT_ONLY"
    if deviations or any(v["status"] != "MATCH" for v in protocol.values()):
        status = "INCOMPLETE_OR_DIFFERENT"
    identities = {k: v[0]["profile_identity"] for k, v in registry.items()}
    identities[terrain.KEM] = reference["cbom"]["declared"]["kem_profile_sha256"]
    bill = dict(schema="pqcr.durable-cbom.v1", canonicalization=FORMAT, run_id=run_id,
                profile_identities=identities, reference_sha256=terrain.BASE,
                requirements_sha256=terrain.TOOLS.get(f"terrain/{host['machine']}.txt"),
                native_vs_reference=native, observations_sha256=digest(canonical(attempts)))
    receipt = dict(schema="pqcr.replay.v2", canonicalization=FORMAT, run_id=run_id,
                   operator=actor, operator_kind=kind, independence="UNVERIFIED", host=host,
                   terrain=location, coordinator_sha256=digest(read(ROOT / ENTRY)),
                   package=package, protocol=protocol, requested=selected,
                   comparison="PQCR-203.update/ordered-outcome-v1", correction=correction,
                   cbom_sha256=digest(canonical(bill)), cases_sha256=digest(canonical(rows)),
                   summary=summary, status=status, first_difference=next(iter(deviations), None))
    receipt["receipt_identity"] = digest(b"PQCR/replay/v2\0" + canonical(receipt))
    return dict(receipt=receipt, cbom=bill, attempts=attempts, cases=rows)


def verify(context, path, pin, parent=None):
    from pqcr.receipt import canonical, parse
    data = read(path)
    require(digest(data) == pin)
    obj = parse(data)
    saved = obj["receipt"]
    reason = saved["correction"]["reason"] if saved["correction"] is not None else None
    rebuilt = build(context, saved["run_id"], saved["operator"], saved["operator_kind"],
                    saved["host"], saved["requested"], obj["attempts"], parent, reason)
    require(canonical(rebuilt) == data)
    return rebuilt


def collect(context, root, args, parent):
    from pqcr.receipt import canonical, parse
    terrain, _, reference, registry, _ = context
    selected = plan(args.profile)
    require(selected or not args.python)
    require(re.fullmatch("[A-Za-z0-9_-]{1,40}", args.operator)
            and not SENTINELS.search(args.operator.encode()))
    require((parent is None) == (args.reason is None))
    if parent:
        previous = parent[1]
        require(previous["requested"] == selected and previous["operator"] == args.operator
                and previous["operator_kind"] == args.kind)
    plain(args.output)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(ROOT.resolve()))
    run_id = uuid4().hex
    host = terrain.operator()
    python = args.python.absolute() if args.python else None
    attempts = {}
    for name in selected:
        cases = [r for r in reference["rows"] if r["profile"] == name]
        attempts[name] = terrain.attempt(python, root, name, registry, cases, host)
    obj = build(context, run_id, args.operator, args.kind, host, selected, attempts, parent, args.reason)
    data = canonical(obj)
    require(parse(data) == obj)
    publish(args.output, data)
    return verify(context, args.output, digest(data), parent)


def report(obj):
    from pqcr.receipt import canonical
    receipt = obj["receipt"]
    return dict(record_sha256=digest(canonical(obj)), operator=receipt["operator"],
                independence=receipt["independence"], package=receipt["package"]["status"],
                runs=receipt["package"]["runs"], history=len(receipt["package"]["history"]),
                protocol=receipt["protocol"], requested=receipt["requested"],
                live=receipt["summary"], correction=receipt["correction"], status=receipt["status"])


def process(args):
    inventory(ROOT, True)
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "package"
        context = setup(root)
        parent = None
        require((args.parent is None) == (args.parent_sha256 is None))
        if args.parent:
            old = verify(context, args.parent, args.parent_sha256)
            parent = args.parent_sha256, old["receipt"]
        if args.action == "verify":
            obj = verify(context, args.path, args.sha256, parent)
        else:
            obj = collect(context, root, args, parent)
        require(digest(read(ROOT / ZIP, 1 << 20)) == PINS[ZIP])
        return report(obj)


def check():
    """Replay the retained set in a closed handoff without executing providers."""
    evidence = ROOT / "evidence/PQCR-206"
    names = ("audit.json", "blocked.json", "corrected.json")
    plain(evidence)
    require({p.name for p in evidence.iterdir()} == set(names))
    pins = {name: digest(read(evidence / name)) for name in names}
    require(read(ROOT / "durable/records.sha256") ==
            "".join(f"{pins[n]}  {n}\n" for n in names).encode("ascii"))
    results = []
    with TemporaryDirectory() as tmp:
        incoming = Path(tmp) / "incoming"
        transfer = stage(incoming)
        for name, code in zip(names, (0, 1, 0)):
            cmd = [sys.executable, "-I", "-B", "-S", incoming / ENTRY, "verify",
                   evidence / name, "--sha256", pins[name]]
            if name == "corrected.json":
                cmd.extend(["--parent", evidence / "blocked.json", "--parent-sha256", pins["blocked.json"]])
            call = subprocess.run(cmd, capture_output=True, timeout=180, cwd=tmp)
            require(call.returncode == code and not call.stderr)
            results.append(json.loads(call.stdout))
    require([r["status"] for r in results] == ["AUDIT_ONLY", "INCOMPLETE_OR_DIFFERENT", "MATCH"])
    require(results[1]["live"]["UNRESOLVED"] == results[2]["live"]["SUPPORTED_AND_MATCHED"] == 76)
    return dict(transfer=transfer, returns=results, providers="NOT_RUN",
                hygiene=dict(undeclared_members=0, sentinel_findings=0, returns_scanned=len(names)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("check")
    commands.add_parser("stage").add_argument("destination", type=Path)
    run = commands.add_parser("run", allow_abbrev=False)
    run.add_argument("output", type=Path)
    run.add_argument("--operator", required=True)
    run.add_argument("--kind", choices=("AUTOMATION", "OPERATOR_DECLARED"), default="OPERATOR_DECLARED")
    run.add_argument("--profile", choices=PROFILES, action="append", default=[])
    run.add_argument("--python", type=Path)
    run.add_argument("--reason", choices=("SETUP", "RECHECK"))
    review = commands.add_parser("verify", allow_abbrev=False)
    review.add_argument("path", type=Path)
    review.add_argument("--sha256", required=True)
    for action in (run, review):
        action.add_argument("--parent", type=Path)
        action.add_argument("--parent-sha256")
    args = parser.parse_args()
    try:
        if args.action == "stage":
            result = stage(args.destination)
        elif args.action == "check":
            result = check()
        else:
            result = process(args)
        print(json.dumps(result, indent=2))
        return int(result.get("status") == "INCOMPLETE_OR_DIFFERENT")
    except ERRORS:
        parser.exit(2, "PQCR-206 transfer, evidence or publication error\n")


if __name__ == "__main__":
    sys.exit(main())
