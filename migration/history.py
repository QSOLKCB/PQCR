"""Pinned, public PQCR-001A history. Never derive trust from a presented key."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pqcr import archive
from pqcr.excavation import pinned_bytes
from pqcr.receipt import parse, require


IDENTITY = "bc9611fdd4d6f8a085381b995e8a0120338d0f07cc6dc493585479812513fc6b"
HISTORY = "evidence/PQCR-001A"


def load(root=ROOT):
    registry = parse(pinned_bytes(root, "migration/corpus.json", IDENTITY))
    original = parse(pinned_bytes(root, HISTORY + "/archive/report.json", registry["report_sha256"]))
    env = parse(pinned_bytes(root, HISTORY + "/environment.json", registry["environment_sha256"]))
    pinned_bytes(root, HISTORY + "/pins.json", registry["pins_sha256"])
    pinned_bytes(root, "uv.lock", registry["lock_sha256"])
    pinned_bytes(root, "cost/evp.py", registry["adapter_sha256"])
    vectors = parse(pinned_bytes(root, archive.VECTORS, registry["vector_sha256"]))
    for name, identity in env["sources"].items():
        if name == "uv.lock":
            continue
        prefix = "scripts/" if name in ("pqcr.py", "provider.py") else "src/pqcr/"
        pinned_bytes(root, prefix + name, identity)

    base = root / HISTORY
    bundles, pins = archive.load(base / "archive", base / "pins.json")
    require(pins == original["pins_sha256"] == archive._pins(bundles), "key pins differ")
    inputs = {}
    for item in registry["fixtures"]:
        signer = item["signer"]
        files = archive._case(bundles, signer, item["case"])
        hashes = {k: archive.digest(v) for k, v in files.items()}
        # Each distinct signer/case was recorded by both historical verifiers.
        sources = [r for r in original["rows"] if r["expected"]["expected_signer"] == signer
                   and r["expected"]["case"] == item["case"]]
        require(item["key_sha256"] == pins[signer] and len(sources) == 2 and
                all(r["input_sha256"] == hashes and r["observed"]["decision"] == item["decision"]
                    and r["observed"]["first_failure"] == item["first_failure"]
                    and ("SIGNATURE" in r["stages"]) == item["signature_check"]
                    for r in sources), "historical case differs")
        inputs[item["id"]] = files
    return registry, inputs, vectors["cases"]
