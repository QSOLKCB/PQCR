"""PQCR-002. Collect public decisions or check a retained record offline."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "src")]

import worker
from pqcr.excavation import CheckError
from pqcr.ledger import read_file
from pqcr.receipt import CATEGORIES, canonical, check_id, parse, require


# The first label owns the key pair. Local controls precede cross-provider cases.
DIRECTIONS = ("AA", "BB", "AB", "BA")
CASES = {
    "original": "AGREED",
    "changed-ciphertext": "DISAGREED",
    "wrong-key": "DISAGREED",
    "short-key": "KEY_LENGTH",
    "short-ciphertext": "CIPHERTEXT_LENGTH",
    "wrong-format": "FORMAT",
}
PROBES = {"provider-unavailable": "UNSUPPORTED", "harness-failure": "HARNESS_ERROR"}
ERRORS = ("PROVIDER_ERROR", "HARNESS_ERROR", "MALFORMED_OUTPUT", "TIMEOUT", "WORKER_FAILED")
REFERENCES = ("encapsulation_key_sha256", "ciphertext_sha256", "recipient_public_key_sha256")


def observation(case, outcome, references):
    """Admit a closed vocabulary and fingerprints of public inputs only."""
    require(type(outcome) is str and type(references) is list, "invalid observation")
    if outcome in ("AGREED", "DISAGREED"):
        require(CASES.get(case) in ("AGREED", "DISAGREED") and len(references) == 3,
                "unexpected comparison")
        for value in references:
            check_id(value)
        require((references[0] != references[2]) == (case == "wrong-key"), "key roles differ")
    else:
        require(not references and (outcome in ERRORS or outcome == "UNSUPPORTED"
                                     or outcome == CASES.get(case)), "unexpected status")
    return {"outcome": outcome, "public": dict(zip(REFERENCES, references))}


def invoke(direction, case):
    try:
        call = subprocess.run([sys.executable, "-I", "-B", str(HERE / "worker.py"), direction, case],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=15, env={})
    except subprocess.TimeoutExpired:
        return observation(case, "TIMEOUT", [])
    except OSError:
        return observation(case, "WORKER_FAILED", [])
    if call.returncode != 0:
        return observation(case, "WORKER_FAILED", [])
    try:
        require(len(call.stdout) <= 220, "oversized response")
        outcome, *refs = call.stdout.decode("ascii").split(" ")
        return observation(case, outcome, refs)
    except (UnicodeError, CheckError):
        return observation(case, "MALFORMED_OUTPUT", [])


def classify(expected, outcome):
    if outcome in ERRORS:
        return "execution_error"
    if outcome == "UNSUPPORTED":
        return "unsupported"
    return "matched" if expected == outcome else "mismatched"


def report(observations, probes):
    rows = []
    schedule = [(d, case) for d in DIRECTIONS for case in CASES]
    require(len(observations) == len(schedule) and len(probes) == len(PROBES), "incomplete run")
    for (direction, case), observed in zip(schedule, observations):
        expected = CASES[case]
        rows.append(dict(id=f"PQCR-002.{direction}.{case}", case=case,
                         key_generator=direction[0], encapsulator=direction[1],
                         decapsulator=direction[0], expected=expected, observed=observed,
                         classification=classify(expected, observed["outcome"])))
    counts = Counter(row["classification"] for row in rows)
    checks = [dict(case=case, expected=PROBES[case], observed=observed)
              for case, observed in zip(PROBES, probes)]
    return dict(schema="pqcr.kem.v1", study_id="PQCR-002", algorithm="ML-KEM-768",
                standard="https://doi.org/10.6028/NIST.FIPS.203",
                errata_notice="2025-11-17",
                errata="https://csrc.nist.gov/files/pubs/fips/203/final/docs/fips-203-potential-updates.xlsx",
                required_providers=worker.PROVIDERS, encoding="raw",
                rows=rows, injected_probes=checks,
                summary={"planned": len(rows), **{key: counts[key] for key in CATEGORIES}})


def run(folder):
    require(not folder.resolve().is_relative_to(ROOT / "studies"), "keep runs outside studies")
    folder.mkdir(mode=0o700)
    observations = [invoke(d, case) for d in DIRECTIONS for case in CASES]
    probes = [invoke("--", case) for case in PROBES]
    data = report(observations, probes)
    raw = canonical(data)
    with (folder / "report.json").open("xb") as stream:
        stream.write(raw)
    return data, hashlib.sha256(raw).hexdigest()


def verify(folder, digest):
    check_id(digest)
    require(not folder.is_symlink() and folder.is_dir()
            and [p.name for p in folder.iterdir()] == ["report.json"], "unexpected inventory")
    raw = read_file(folder / "report.json")
    require(hashlib.sha256(raw).hexdigest() == digest, "report digest differs")
    data = parse(raw)

    def recover(row):
        observed = row["observed"]
        refs = observed["public"]
        require(type(refs) is dict, "invalid references")
        return observation(row["case"], observed["outcome"],
                           [refs[k] for k in REFERENCES] if refs else [])

    try:
        rebuilt = report([recover(row) for row in data["rows"]],
                         [recover(row) for row in data["injected_probes"]])
    except (KeyError, TypeError):
        raise CheckError("invalid record") from None
    require(canonical(rebuilt) == raw, "report structure or claims differ")
    return rebuilt, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("run").add_argument("directory", type=Path)
    read = modes.add_parser("verify")
    read.add_argument("directory", type=Path)
    read.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            data, digest = run(args.directory)
        else:
            data, digest = verify(args.directory, args.sha256)
    except (OSError, CheckError, RuntimeError):
        parser.exit(1, "PQCR-002: invalid evidence or local I/O failure\n")
    probes = data["injected_probes"]
    passed = sum(p["observed"]["outcome"] == p["expected"] for p in probes)
    summary = data["summary"]
    print(json.dumps(dict(operation=args.command, report_sha256=digest, summary=summary,
                          probes_matched=passed, originals={
                              r["id"]: r["observed"]["outcome"]
                              for r in data["rows"] if r["case"] == "original"}), indent=2))
    return 0 if summary["matched"] == summary["planned"] and passed == len(probes) else 1


if __name__ == "__main__":
    sys.exit(main())
