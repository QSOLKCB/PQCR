"""Independent expectations for the simulator, decision order and failure paths."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr import glass, ledger, qualification, receipt
from pqcr.excavation import CheckError, MANIFEST, SAMPLE


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.files = glass.bundle("A", "original")
        self.provider = glass.SimulatedProvider("B")

    def decide(self, files, provider=None):
        return glass.evaluate(files, glass.PINS["A"], provider or self.provider)

    def test_all_twenty_controls(self):
        plain, empty = glass.attempt("control")
        diagnostic, traces = glass.attempt("control", diagnostics=True)
        self.assertEqual(empty, {})
        self.assertEqual(receipt.seal(receipt.canonical(plain)),
                         receipt.seal(receipt.canonical(diagnostic)))
        order = ["REQUIRED_INPUT", "FILENAME_POLICY", "KEY_TRUST", "SIGNATURE",
                 "MANIFEST_FORMAT", "PAYLOAD_DIGEST"]
        expected = {"original": None, "changed-payload": "PAYLOAD_DIGEST",
                    "changed-manifest": "SIGNATURE", "unexpected-signer": "KEY_TRUST",
                    "missing-signature": "REQUIRED_INPUT"}
        self.assertEqual(len(traces), 20)
        for row in plain["observations"]:
            failure = expected[row["id"].split(".")[-1]]
            self.assertEqual(row["first_failure"], failure)
            self.assertEqual(row["decision"], "REJECT" if failure else "ACCEPT")
            self.assertEqual(traces[row["id"]], order[:order.index(failure)+1] if failure else order)

    def test_independent_pin_and_pristine_cases(self):
        swapped = glass.bundle("A", "unexpected-signer")
        self.assertEqual(swapped, glass.bundle("B", "original"))
        provider = Mock()
        self.assertEqual(self.decide(swapped, provider)["first_failure"], "KEY_TRUST")
        provider.verify.assert_not_called()
        self.assertEqual(glass.evaluate(swapped, glass.PINS["B"], self.provider)["decision"], "ACCEPT")
        self.assertNotIn("manifest.sig", glass.bundle("A", "missing-signature"))
        self.assertEqual(glass.bundle("A", "changed-payload")["sample.txt"], SAMPLE + b"\n")
        self.assertEqual(glass.bundle("A", "changed-manifest")["manifest.txt"], b"2" + MANIFEST[1:])
        self.assertEqual(self.files, glass.bundle("A", "original"))

    def test_first_failure_precedence(self):
        files = glass.bundle("A", "unexpected-signer")
        files["unexpected"] = b""
        del files["manifest.sig"]
        self.assertEqual(self.decide(files)["first_failure"], "REQUIRED_INPUT")
        files["manifest.sig"] = b"0" * 3309
        self.assertEqual(self.decide(files)["first_failure"], "FILENAME_POLICY")
        del files["unexpected"]
        self.assertEqual(self.decide(files)["first_failure"], "KEY_TRUST")
        files["public.key"] = glass.PINS["A"]
        files["manifest.txt"] = b"malformed"
        self.assertEqual(self.decide(files)["first_failure"], "SIGNATURE")

    def test_bounds_and_inventory_before_provider(self):
        provider = Mock()
        for name, value in (("manifest.txt", b""), ("manifest.txt", b"x" * 257),
                            ("sample.txt", b""), ("sample.txt", b"x" * 4097),
                            ("public.key", b"k"*1951), ("manifest.sig", b"s"*3310),
                            ("../extra", b"x"), ("sample.txt", "text")):
            with self.subTest(name=name):
                self.assertEqual(self.decide({**self.files, name: value}, provider)["first_failure"],
                                 "FILENAME_POLICY")
        provider.verify.assert_not_called()

    def test_manifest_grammar_after_positive_stub(self):
        provider = Mock()
        provider.verify.return_value = True
        for raw in (MANIFEST * 2, MANIFEST[:-1] + b"\r\n", MANIFEST + b"\0",
                    MANIFEST.replace(b"sample.txt", b"../sample.txt"), MANIFEST.upper(),
                    MANIFEST.replace(b"sample", "sämple".encode()), MANIFEST[:-1],
                    MANIFEST.replace(b"  ", b" ")):
            self.assertEqual(self.decide({**self.files, "manifest.txt": raw}, provider)
                             ["first_failure"], "MANIFEST_FORMAT")
        self.assertEqual(self.decide(glass.bundle("A", "changed-manifest"), provider)
                         ["first_failure"], "PAYLOAD_DIGEST")

    def test_simulator_response_types(self):
        for mode, status, reason in (
            ("timeout", "EXECUTION_ERROR", "TIMEOUT"), ("error", "EXECUTION_ERROR", "PROVIDER_ERROR"),
            ("unsupported", "UNSUPPORTED", "CAPABILITY_MISSING"),
            ("malformed", "EXECUTION_ERROR", "MALFORMED_OUTPUT"),
        ):
            provider = glass.SimulatedProvider("A", mode)
            self.assertEqual(self.decide(glass.bundle("A", "changed-manifest"), provider),
                             {"status": status, "reason": reason})
        provider = Mock()
        for raw in (None, 0, 1, "SENTINEL", b"reject"):
            provider.verify.return_value = raw
            self.assertEqual(self.decide(self.files, provider),
                             {"status": "EXECUTION_ERROR", "reason": "MALFORMED_OUTPUT"})

    def test_diagnostics_never_collect_raw_errors(self):
        trace, provider = [], Mock()
        provider.verify.side_effect = OSError("SENTINEL")
        result = glass.evaluate(self.files, glass.PINS["A"], provider, trace=trace)
        self.assertEqual(trace[-1], "SIGNATURE")
        self.assertNotIn("SENTINEL", repr((trace, result)))


class QualificationTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "output"

    def test_schedule_and_bounds(self):
        self.assertEqual(qualification.CYCLES, 1000)
        self.assertEqual(list(qualification.schedule(1)), ["control"])
        self.assertEqual(list(qualification.schedule(10)), ["faults", "control"])
        self.assertEqual(list(qualification.schedule(100)), ["faults", "interrupted", "control"])

    @patch.object(qualification, "CYCLES", 100)
    def test_full_window_replay_and_retention(self):
        report = qualification.qualify(self.root)
        self.assertEqual(report["attempts"], {"control": 100, "faults": 10, "interrupted": 1})
        self.assertEqual(report["recoveries"], 1)
        self.assertEqual(report["summaries"]["interrupted"]["unexecuted"], 13)
        self.assertEqual(report["summaries"]["faults"]["execution_error"], 30)
        self.assertEqual(report["summaries"]["control"]["matched"], 2000)
        self.assertEqual(report["diagnostic_pairs"], 111)
        log = (self.root / "measurements.jsonl").read_text().splitlines()
        self.assertEqual(len(log), 2)
        self.assertIn("source_sha256", log[0])
        self.assertIn("delta_from_first", log[1])
        self.assertEqual(report, qualification.replay(self.root))
        with self.assertRaises(CheckError):
            qualification.qualify(self.root)
        self.assertEqual(len(list((self.root / "receipts").iterdir())), 111)

    @patch.object(qualification, "CYCLES", 1)
    def test_detects_extra_changed_and_missing_records(self):
        qualification.qualify(self.root)
        folder = self.root / "receipts"
        path, = folder.iterdir()
        extra = folder / "extra"
        extra.touch()
        with self.assertRaises(CheckError):
            qualification.replay(self.root)
        extra.unlink()
        path.write_bytes(b"{}")
        with self.assertRaises(CheckError):
            qualification.replay(self.root)
        path.unlink()
        with self.assertRaises(CheckError):
            qualification.replay(self.root)

    @patch.object(qualification, "CYCLES", 1)
    def test_rejects_forged_summary(self):
        qualification.qualify(self.root)
        (self.root / "summary.json").write_bytes(b"{}")
        with self.assertRaises(CheckError):
            qualification.replay(self.root)

    def test_parity_failure_retains_plain_receipt(self):
        original = glass.attempt

        def divergent(*args, **kwargs):
            result, traces = original(*args, **kwargs)
            if traces:
                result["observations"][1]["first_failure"] = "SIGNATURE"
            return result, traces

        with patch.object(glass, "attempt", divergent), self.assertRaisesRegex(CheckError, "parity"):
            qualification.qualify(self.root)
        self.assertFalse((self.root / "summary.json").exists())
        path, = (self.root / "receipts").iterdir()
        self.assertEqual(ledger.replay(path.parent, path.stem)["summary"]["matched"], 20)

    def test_cli_trace(self):
        data = subprocess.check_output([sys.executable, "-I", "-B", ROOT / "scripts/pqcr.py",
                                        "glass", "trace", "faults"], timeout=10)
        result = receipt.parse(data)
        self.assertEqual(result["scope"], "SYNTHETIC")
        self.assertEqual(result["stages"]["PQCR-001.AB.changed-manifest"][-1], "SIGNATURE")
        self.assertEqual(result["attempt"]["observations"][7]["reason"], "TIMEOUT")
