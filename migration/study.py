"""PQCR-004. Compare frozen public cases before, during and after a verifier switch."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from history import HISTORY, IDENTITY, ROOT, load
from pqcr import archive, glass, ledger
from pqcr.excavation import CheckError
from pqcr.receipt import canonical, check_id, parse, require


SCHEDULE = (("baseline", "A"), ("baseline", "B"), ("replacement", "C"),
            ("rollback", "A"), ("rollback", "B"))
MATCH = "SUPPORTED_AND_MATCHED"
DIFFERENT = "SUPPORTED_BUT_DIFFERENT"
UNSUPPORTED = "EXPLICITLY_UNSUPPORTED"
FAILED = "EXECUTION_FAILED"
ANSWERS = ("ACCEPT", "REJECT", "UNSUPPORTED", "PROVIDER_ERROR", "MALFORMED_OUTPUT", "TIMEOUT")
FAILURES = ("UNSUPPORTED", "PROBE_FAILED", "TIMEOUT", "WORKER_FAILED", "MALFORMED_OUTPUT",
            "IDENTITY_DRIFT", "UNSUPPORTED_FORMAT")


def validate(label, evidence, registry):
    require(type(evidence) is dict, "invalid evidence")
    if evidence.keys() == {"error"}:
        require(evidence["error"] in FAILURES, "unknown failure")
        return
    require(evidence.keys() == {"provider", "controls", "signatures"}, "unexpected fields")
    info = evidence["provider"]
    require(type(info) is dict and info.keys() == {"package", "backend", "version", "native_sha256"},
            "invalid provider")
    check_id(info["native_sha256"])
    expected = registry["providers"][label]
    if label == "C":
        require(info["package"] == expected["package"] and info["backend"] == expected["backend"]
                and type(info["version"]) is str and re.fullmatch(r"3\.5\.[0-9]+", info["version"]),
                "unexpected replacement")
    else:
        require(info == expected, "historical provider identity differs")
    vectors, signatures = evidence["controls"], evidence["signatures"]
    required = {r["id"] for r in registry["fixtures"] if r["signature_check"]}
    require(type(vectors) is list and len(vectors) == 2 and type(signatures) is dict
            and signatures.keys() == required and all(a in ANSWERS for a in vectors + list(signatures.values())),
            "invalid observation coverage")


def collect(label, registry):
    if any(item["format"] not in registry["supported_formats"][label] for item in registry["fixtures"]):
        return {"error": "UNSUPPORTED_FORMAT"}
    try:
        result = subprocess.run([sys.executable, "-I", "-B", str(HERE / "reader.py"), label],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=150, env={})
        if result.returncode:
            return {"error": "WORKER_FAILED"}
        data = parse(result.stdout)
        if (label in ("A", "B") and type(data) is dict and "provider" in data
                and data["provider"] != registry["providers"][label]):
            return {"error": "IDENTITY_DRIFT"}
        validate(label, data, registry)
        return data
    except subprocess.TimeoutExpired:
        return {"error": "TIMEOUT"}
    except OSError:
        return {"error": "WORKER_FAILED"}
    except CheckError:
        return {"error": "MALFORMED_OUTPUT"}


class Recorded:
    """Supply exactly one recorded signature verdict at the protocol's signature stage."""

    def __init__(self, answer):
        self.answer = answer
        self.called = False

    def verify(self, key, message, signature):
        require(not self.called and self.answer in ("ACCEPT", "REJECT"), "missing signature verdict")
        self.called = True
        return self.answer == "ACCEPT"


def classify(item, inputs, evidence, controls):
    row = dict(id=item["id"], observed=None)
    if "error" in evidence:
        error = evidence["error"]
        state = UNSUPPORTED if error in ("UNSUPPORTED", "UNSUPPORTED_FORMAT") else FAILED
        return dict(row, outcome=state, reason=error)

    answer = evidence["signatures"].get(item["id"])
    for result in [*evidence["controls"], answer]:
        if result == "UNSUPPORTED":
            return dict(row, outcome=UNSUPPORTED, reason="CAPABILITY_MISSING")
        if result not in (None, "ACCEPT", "REJECT"):
            return dict(row, outcome=FAILED, reason=result)
    verifier = Recorded(answer)
    trusted = inputs[item["signer"] + ".original"]["public.key"]
    observed = glass.evaluate(inputs[item["id"]], trusted, verifier)
    require(verifier.called == item["signature_check"], "signature stage drift")
    row["observed"] = observed
    if evidence["controls"] != controls:
        return dict(row, outcome=DIFFERENT, reason="VECTOR_MISMATCH")
    if observed["decision"] != item["decision"]:
        return dict(row, outcome=DIFFERENT, reason="DECISION_MISMATCH")
    if observed["first_failure"] != item["first_failure"]:
        return dict(row, outcome=DIFFERENT, reason="STAGE_MISMATCH")
    return dict(row, outcome=MATCH, reason="EXPECTED_DECISION_AND_STAGE")


def replay_original(registry):
    # Invoke 001A itself. It compares all 20 rows and canonical bytes before returning.
    base = ROOT / HISTORY
    try:
        replay = archive.execute(base / "archive", base / "pins.json")
    except (OSError, CheckError):
        return None
    expected = {k: registry["providers"][k] for k in ("A", "B")}
    if replay["providers"] != expected or replay["report_sha256"] != registry["report_sha256"]:
        return None
    return replay["report_sha256"]


def report(corpus, readings, replay):
    registry, inputs, vectors = corpus
    controls = [v["expected"] for v in vectors]
    require(len(readings) == len(SCHEDULE) and replay in (None, registry["report_sha256"]),
            "incomplete migration")
    phases = []
    totals = Counter()
    for (phase, label), evidence in zip(SCHEDULE, readings):
        validate(label, evidence, registry)
        rows = [classify(item, inputs, evidence, controls) for item in registry["fixtures"]]
        counts = Counter(row["outcome"] for row in rows)
        totals.update(counts)
        phases.append(dict(phase=phase, verifier=label, evidence=evidence, rows=rows,
                           matched=counts[MATCH]))
    n = len(registry["fixtures"])
    restored = replay is not None and all(
        p["matched"] == n for p in phases if p["phase"] in ("baseline", "rollback")
    )
    summary = {state: totals[state] for state in (MATCH, DIFFERENT, UNSUPPORTED, FAILED)}
    return dict(schema="pqcr.migration.v1", study_id="PQCR-004", corpus_sha256=IDENTITY,
                phases=phases, summary=summary, original_replay_sha256=replay,
                rollback="RESTORED" if restored else "UNCONFIRMED")


def run(folder):
    corpus = load()
    require(not folder.resolve().is_relative_to(ROOT / "studies"), "choose a separate directory")
    folder.mkdir(mode=0o700)
    readings = [collect(label, corpus[0]) for _, label in SCHEDULE]
    # An unavailable or failed candidate must never suppress the rollback attempt.
    replay = replay_original(corpus[0])
    data = report(corpus, readings, replay)
    raw = canonical(data)
    with (folder / "report.json").open("xb") as stream:
        stream.write(raw)
    return data, archive.digest(raw)


def verify(folder, identity):
    check_id(identity)
    require(not folder.is_symlink() and folder.is_dir() and
            [p.name for p in folder.iterdir()] == ["report.json"], "inventory differs")
    raw = ledger.read_file(folder / "report.json")
    require(archive.digest(raw) == identity, "report digest differs")
    data = parse(raw)
    try:
        readings = [phase["evidence"] for phase in data["phases"]]
        rebuilt = report(load(), readings, data["original_replay_sha256"])
    except (KeyError, TypeError):
        raise CheckError("invalid migration record") from None
    require(canonical(rebuilt) == raw, "migration claims differ")
    return rebuilt, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("run").add_argument("directory", type=Path)
    audit = modes.add_parser("verify")
    audit.add_argument("directory", type=Path)
    audit.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            data, identity = run(args.directory)
        else:
            data, identity = verify(args.directory, args.sha256)
    except (CheckError, OSError, RuntimeError):
        parser.exit(1, "PQCR-004: invalid corpus, report or local path\n")
    print(json.dumps(dict(operation=args.command, report_sha256=identity,
                          summary=data["summary"], rollback=data["rollback"],
                          phases=[dict(phase=p["phase"], verifier=p["verifier"], matched=p["matched"],
                                       provider=p["evidence"].get("provider", p["evidence"].get("error")))
                                  for p in data["phases"]]), indent=2))
    return int(data["rollback"] != "RESTORED" or
               any(data["summary"][k] for k in (DIFFERENT, UNSUPPORTED, FAILED)))


if __name__ == "__main__":
    sys.exit(main())
