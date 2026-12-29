"""Public corpus and adapter boundaries. The separate interop job requires both wheels."""

from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr import archive, glass, receipt
from pqcr.excavation import CheckError, MANIFEST, SAMPLE
from pqcr.plan import matrix

STUDY = ROOT / "evidence/PQCR-001A"
PUBLIC = STUDY / "archive"
PINS = STUDY / "pins.json"


class EvidenceTests(unittest.TestCase):
    def test_retained_study(self):
        bundles, pins = archive.load(PUBLIC, PINS)
        self.assertEqual(pins, archive._pins(bundles))
        self.assertNotEqual(pins["A"], pins["B"])
        raw = (PUBLIC / "report.json").read_bytes()
        report = receipt.parse(raw)
        self.assertEqual(receipt.canonical(report), raw)
        self.assertEqual(report["schema"], "pqcr.archive.v1")
        self.assertEqual(report["pins_sha256"], pins)
        self.assertEqual(report["summary"]["matched"], 20)
        self.assertEqual([row["expected"] for row in report["rows"]], matrix()["rows"])
        self.assertEqual(Counter(row["observed"]["first_failure"] for row in report["rows"]),
                         {None: 4, "SIGNATURE": 4, "PAYLOAD_DIGEST": 4, "KEY_TRUST": 4,
                          "REQUIRED_INPUT": 4})
        self.assertEqual(sum("SIGNATURE" in r["stages"] for r in report["rows"]), 12)
        environment = json.loads((STUDY / "environment.json").read_bytes())
        self.assertEqual(environment["report_sha256"], archive.digest(raw))
        for calls in environment["calls"].values():
            self.assertEqual(Counter(c["operation"] for c in calls),
                             {"probe": 1, "verify": 8, "sign": 1})
            self.assertTrue(all(c["exit_code"] == "0" for c in calls))

    def test_vectors_public_only(self):
        raw = (ROOT / archive.VECTORS).read_bytes()
        self.assertEqual(archive.digest(raw), archive.VECTOR_SHA)
        data = receipt.parse(raw)
        self.assertEqual(data["context"], "")
        self.assertEqual(data["parameterSet"], "ML-DSA-65")
        self.assertEqual([t["expected"] for t in data["cases"]], ["ACCEPT", "REJECT"])
        for case in data["cases"]:
            self.assertEqual(set(case), {"source", "tgId", "tcId", "expected",
                                         "message", "pk", "signature"})
            self.assertEqual(len(bytes.fromhex(case["pk"])), 1952)
            self.assertEqual(len(bytes.fromhex(case["signature"])), 3309)

    def test_mutations_are_independent(self):
        bundles, _ = archive.load(PUBLIC, PINS)
        self.assertEqual(archive._case(bundles, "A", "unexpected-signer"), bundles["B"])
        self.assertEqual(archive._case(bundles, "B", "changed-payload")["sample.txt"], SAMPLE + b"\n")
        self.assertEqual(archive._case(bundles, "A", "changed-manifest")["manifest.txt"],
                         b"2" + MANIFEST[1:])
        self.assertNotIn("manifest.sig", archive._case(bundles, "B", "missing-signature"))
        self.assertEqual(bundles, archive.load(PUBLIC, PINS)[0])

    def test_pins_are_required_before_provider_calls(self):
        bundles, pins = archive.load(PUBLIC, PINS)
        with self.assertRaisesRegex(CheckError, "pins"):
            archive.measure(bundles, {"A": pins["B"], "B": pins["A"]}, {}, [])
        with self.assertRaisesRegex(CheckError, "external"):
            archive.load(PUBLIC, PUBLIC / "report.json")

    def test_closed_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "public"
            shutil.copytree(PUBLIC, copy)
            path = copy / "A/manifest.sig"
            path.unlink()
            path.symlink_to(PUBLIC / "A/manifest.sig")
            with self.assertRaises(CheckError):
                archive.load(copy, PINS)
            path.unlink()
            path.write_bytes(b"short")
            with self.assertRaises(CheckError):
                archive.load(copy, PINS)
            (copy / "extra").touch()
            with self.assertRaisesRegex(CheckError, "inventory"):
                archive.load(copy, PINS)

    def test_recording_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(CheckError, "new study directory"):
                archive.execute(Path(temp))

    def test_replay_requires_exact_report(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "public"
            shutil.copytree(PUBLIC, copy)
            saved = receipt.parse((copy / "report.json").read_bytes())
            (copy / "report.json").write_bytes(b"{}")
            with patch.object(archive, "preflight", return_value=({}, [])), \
                    patch.object(archive, "measure", return_value=saved), \
                    self.assertRaisesRegex(CheckError, "differs"):
                archive.execute(copy, PINS)


class AdapterTests(unittest.TestCase):
    @patch("subprocess.run")
    def test_provider_failures_are_not_signature_rejections(self, run):
        worker = archive.Provider("A")
        files = glass.bundle("A", "changed-manifest")
        for code, output, reason in [(3, b"", "CAPABILITY_MISSING"), (4, b"REJECT", "PROVIDER_ERROR"),
                                     (0, b"????", "MALFORMED_OUTPUT")]:
            run.return_value = subprocess.CompletedProcess([], code, output, b"SENTINEL")
            result = glass.evaluate(files, glass.PINS["A"], worker)
            self.assertEqual(result["reason"], reason)
            self.assertNotIn("decision", result)
        run.side_effect = subprocess.TimeoutExpired("adapter", 15)
        self.assertEqual(glass.evaluate(files, glass.PINS["A"], worker)["reason"], "TIMEOUT")
        self.assertNotIn("SENTINEL", repr(worker.calls))

    def test_missing_capability_does_not_count_as_a_match(self):
        bundles, pins = archive.load(PUBLIC, PINS)
        offline = Mock()
        offline.verify.side_effect = NotImplementedError
        report = archive.measure(bundles, pins, {"A": offline, "B": offline}, [])
        self.assertEqual(report["summary"]["unsupported"], 12)
        self.assertEqual(report["summary"]["matched"], 8)

    def test_signing_output_must_have_exact_size(self):
        with patch.object(archive.Provider, "call", return_value=b"invalid"):
            with self.assertRaises(CheckError):
                archive.Provider("B").sign()

    def test_private_worker_failures_return_no_raw_output(self):
        with patch.object(archive.Provider, "call", side_effect=NotImplementedError):
            with tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "failed"
                with self.assertRaisesRegex(CheckError, "unsupported"):
                    archive.execute(output)
                self.assertFalse((output / "archive").exists())
                self.assertTrue((output / "environment.json").is_file())
