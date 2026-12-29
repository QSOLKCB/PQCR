"""Run the three isolated PQCR-203 phases or audit their public records offline."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agility import protocol as p
from pqcr import cbom
from pqcr.ledger import read_file
from pqcr.receipt import canonical, check_id, parse, require

RETAINED = p.ROOT / "evidence/PQCR-203"
INVALID = (AttributeError, IndexError, KeyError, TypeError, ValueError, RecursionError)


def invoke(python, phase, run, inputs):
    try:
        proc = subprocess.run([python, "-I", "-B", Path(__file__).with_name("worker.py"), phase],
                              env={}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=360)
    except FileNotFoundError:
        raw = dict(error=p.ABSENT)
    except subprocess.TimeoutExpired:
        raw = dict(error="TIMEOUT")
    except OSError:
        raw = dict(error="WORKER_FAILED")
    else:
        if proc.returncode:
            raw = dict(error="WORKER_FAILED")
        else:
            try:
                raw = parse(proc.stdout)
                require(canonical(raw) == proc.stdout, "worker encoding")
                return p.phase_record(run, phase, raw, inputs)
            except INVALID:
                raw = dict(error="MALFORMED_OUTPUT")
    return p.phase_record(run, phase, raw, inputs)


def delta(left, right):
    before, after = left["cbom"], right["cbom"]
    providers = {}
    for alg in (p.DSA, p.KEM):
        providers[alg] = {}
        for label in "AB":
            a, b = [bill["observed"].get("providers", {}).get(alg, {}).get(label)
                    for bill in (before, after)]
            providers[alg][label] = (
                {k: [a[k], b[k]] for k in a if a[k] != b[k]}
                if isinstance(a, dict) and isinstance(b, dict) else p.UNKNOWN)
    old, new = [bill["declared"]["wheels"] for bill in (before, after)]
    x, y = [bill["observed"].get("environment") for bill in (before, after)]
    host = p.UNKNOWN if not x or not y else sorted(k for k in x if x[k] != y[k])
    return dict(providers=providers, changed_environment=host,
                changed_wheels=sorted(k for k in old if old[k] != new[k]),
                changed_cases=[a["id"] for a, b in zip(left["rows"], right["rows"], strict=True)
                               if a != b])


def matrix(run, records):
    require(type(run) is str and re.fullmatch("[0-9a-f]{32}", run), "invalid run")
    phases = {}
    for name in p.PHASES:
        doc = records[name]
        passed = doc["summary"][p.MATCH] == len(doc["rows"])
        measured = [t for t in doc["timings"] if t["status"] == "COMPLETE"]
        phases[name] = dict(sha256=cbom.sha(doc), receipt_identity=doc["receipt"]["receipt_identity"],
                            error=doc["cbom"]["observed"].get("error"),
                            summary=doc["summary"], samples=sum(len(t["ns"]) for t in measured),
                            functional="MATCH" if passed else "INCOMPLETE_OR_DIFFERENT")
    base, update, rollback = [records[k] for k in p.PHASES]
    if phases["rollback"]["error"] == p.ABSENT:
        restored = "UNAVAILABLE"
    elif any(phases[k]["functional"] != "MATCH" for k in ("baseline", "rollback")):
        restored = "UNCONFIRMED"
    elif base["cbom"]["observed"] != rollback["cbom"]["observed"] or base["rows"] != rollback["rows"]:
        restored = "DIFFERENT"
    elif phases["update"]["error"]:
        restored = "BASELINE_REPLAYED"
    else:
        restored = "RESTORED"
    change = delta(base, update)
    complete = all(v["functional"] == "MATCH" and v["samples"] == len(p.NAMES) * p.SAMPLES
                   for v in phases.values()) and restored == "RESTORED"
    complete &= change["changed_environment"] == ["metadata_sha256"]
    return dict(schema="pqcr.agility.v1", scope="LIVE", canonicalization=p.profiles.FORMAT,
                run_id=run, phases=phases, baseline_to_update=change,
                update_to_rollback=delta(update, rollback), rollback=restored,
                status="MATCH" if complete else "INCOMPLETE_OR_DIFFERENT")


def write(path, obj):
    raw = canonical(obj)
    require(parse(raw) == obj, "record size or encoding")
    with path.open("xb") as stream:
        stream.write(raw)


def study(folder, baseline, update, rollback):
    inputs = p.corpus()
    run = uuid4().hex
    require(not any(x.is_symlink() for x in folder.parents), "destination")
    folder.mkdir(mode=0o700)
    records = {}
    for phase, python in zip(p.PHASES, (baseline, update, rollback), strict=True):
        record = invoke(python, phase, run, inputs)
        write(folder / f"{phase}.json", record)
        records[phase] = record
    result = matrix(run, records)
    write(folder / "matrix.json", result)
    return audit(folder, cbom.sha(result))


def audit(folder, pin):
    check_id(pin)
    names = {f"{k}.json" for k in (*p.PHASES, "matrix")}
    require(folder.is_dir() and not any(x.is_symlink() for x in (folder, *folder.parents))
            and {x.name for x in folder.iterdir()} == names, "inventory")
    raw = read_file(folder / "matrix.json")
    require(p.archive.digest(raw) == pin, "matrix digest")
    manifest = parse(raw)
    run = manifest["run_id"]
    records = {}
    inputs = p.corpus()
    for phase in p.PHASES:
        data = read_file(folder / f"{phase}.json")
        require(p.archive.digest(data) == manifest["phases"][phase]["sha256"], "phase digest")
        records[phase] = p.reconstruct(parse(data), run, phase, inputs)
        require(canonical(records[phase]) == data, "phase evidence")
    result = matrix(run, records)
    require(canonical(result) == raw, "matrix claims")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    run = commands.add_parser("run")
    run.add_argument("directory", type=Path)
    run.add_argument("--baseline", required=True, type=Path)
    run.add_argument("--update", required=True, type=Path)
    run.add_argument("--rollback", type=Path, help="defaults to a fresh process in the baseline environment")
    verify = commands.add_parser("verify")
    verify.add_argument("directory", type=Path)
    verify.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            result = study(args.directory, args.baseline, args.update, args.rollback or args.baseline)
        elif args.command == "verify":
            result = audit(args.directory, args.sha256)
        else:
            pin = read_file(p.ROOT / "agility" / "matrix.sha256")
            result = audit(RETAINED, pin.decode("ascii").strip())
    except INVALID + (OSError,):
        parser.exit(2, "PQCR-203: invalid evidence, input or local I/O failure\n")
    print(json.dumps(dict(operation=args.command, matrix_sha256=cbom.sha(result),
                          status=result["status"], phases=result["phases"],
                          rollback=result["rollback"]), indent=2))
    return int(result["status"] != "MATCH")


if __name__ == "__main__":
    sys.exit(main())
