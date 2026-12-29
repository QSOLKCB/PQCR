"""Run only after package.py has authenticated the frozen source inventory."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from capsule import verify as capsule
from scripts import cbom
from witness import verify as witness


def audit():
    registry = cbom.profiles.registry(ROOT / "profiles")
    runs = cbom.check(registry)["runs"]
    ledger = witness.ledger(ROOT / "tests/fixtures/ledger")
    expected = (ROOT / "evidence/PQCR-001B/ledger.json").read_bytes()
    if witness.encode(witness.comparison(ledger)) + b"\n" != expected:
        raise ValueError("ledger witness")
    with TemporaryDirectory() as tmp:
        history = capsule.audit(ROOT, Path(tmp) / "kit")
    records = []
    for label, result in history.items():
        identity = result["record_sha256"]
        data = (ROOT / "evidence/PQCR-006/records" / (identity + ".json")).read_bytes()
        records.append(dict(label=label, identity=identity, outcome=result["outcome"],
                            corrects=result["corrects"], reason=json.loads(data)["metadata"]["reason"]))
    bindings = []
    for run in runs:
        name = run["profile_id"]
        bindings.append(dict(run_id=run["run_id"], profile_id=name,
                             profile_identity=registry[name][0]["profile_identity"],
                             cbom_sha256=run["cbom_sha256"], receipt_identity=run["receipt_identity"],
                             status=run["status"]))
    return dict(ledger_identity=ledger["receipt_identity"], report_sha256=capsule.REPORT_SHA,
                records=records, runs=bindings)


if __name__ == "__main__":
    print(json.dumps(audit()))
