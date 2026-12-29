"""Standard-library witness tests. The offline interop job runs the real providers."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "witness"))
import verify as witness

PUBLIC = ROOT / "evidence/PQCR-001A"
RESULT = ROOT / "evidence/PQCR-001B"
LEDGER = ROOT / "tests/fixtures/ledger"
VECTORS = ROOT / "tests/vectors/ml-dsa-65.json"


class EncodingTests(unittest.TestCase):
    def test_profile(self):
        value = {"b": [None, 0, 2**53 - 1, '→\b\f\n\r\t\x00\x1f"\\'], "a": {"z": 1, "x": 2}}
        self.assertEqual(witness.encode(value), json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
        self.assertNotEqual(witness.encode("é"), witness.encode("e\u0301"))
        for invalid in (True, False, 1.0, float("inf"), -1, 2**53, {"→": 1}, "\ud800"):
            with self.subTest(invalid=invalid), self.assertRaises((witness.Disagreement, UnicodeError)):
                witness.encode(invalid)

    def test_standalone_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            shutil.copy(ROOT / "witness/verify.py", folder)
            shutil.copytree(LEDGER, folder / "fixtures")
            cmd = [sys.executable, "-I", "-B", "verify.py", "ledger", "fixtures"]
            original = subprocess.check_output(cmd, cwd=tmp)
            self.assertEqual(original, (RESULT / "ledger.json").read_bytes())
            golden = folder / "fixtures/golden.json"
            self.assertEqual(subprocess.check_output(cmd + ["--emit-report"], cwd=tmp),
                             golden.read_bytes())
            for name, data in (("golden.json", golden.read_bytes().replace("→".encode(), b"\\u2192")),
                               ("attempt.json", b"UNTRUSTED")):
                (folder / "fixtures" / name).write_bytes(data)
                result = subprocess.run(cmd + ["--emit-report"], cwd=tmp, capture_output=True)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                self.assertNotIn(b"UNTRUSTED", result.stderr)
                shutil.copy(LEDGER / name, folder / "fixtures")


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "archive"
        shutil.copytree(PUBLIC / "archive", self.folder)
        self.trust = self.root / "pins.json"
        shutil.copy(PUBLIC / "pins.json", self.trust)
        self.report = self.folder / "report.json"
        # Stand-ins answer by message so each replay sees the same controls.
        accepted = {(self.folder / "A/manifest.txt").read_bytes(),
                    bytes.fromhex(json.loads(VECTORS.read_bytes())["cases"][0]["message"])}
        self.backends = {label: Mock(side_effect=lambda key, msg, sig: msg in accepted)
                         for label in "AB"}

    def replay(self):
        return witness.archive(self.folder, self.trust, VECTORS, self.backends)

    def test_exact_report_and_stop_points(self):
        report = self.replay()
        self.assertEqual(witness.encode(report), self.report.read_bytes())
        self.assertEqual(witness.comparison(report), json.loads((RESULT / "archive.json").read_bytes()))
        for backend in self.backends.values():
            self.assertEqual(backend.call_count, 8)
        for row in report["rows"]:
            failure = row["observed"]["first_failure"]
            if failure:
                self.assertEqual(row["stages"][-1], failure)

    def test_untrusted_report_cannot_direct_replay(self):
        data = json.loads(self.report.read_bytes())
        data["rows"][1]["observed"]["first_failure"] = "SIGNATURE"
        self.report.write_bytes(witness.encode(data))
        with self.assertRaisesRegex(witness.Disagreement, "AA.changed-payload"):
            self.replay()
        self.assertEqual(sum(b.call_count for b in self.backends.values()), 16)

    def test_byte_drift_and_rewritten_claims(self):
        raw = self.report.read_bytes()
        data = json.loads(raw)
        data["rows"][0]["input_sha256"]["public.key"] = "0" * 64
        changed = witness.encode(data)
        for modified in (raw + b"\n", changed, raw.replace(b'"matched":20', b'"matched":19'),
                         raw.replace(b'"SIGNATURE",', b'"KEY_TRUST",'),
                         raw.replace(b"PQCR-001.AA.original", b"PQCR-001.BB.original")):
            with self.subTest(size=len(modified)), self.assertRaisesRegex(witness.Disagreement,
                                                                        "report differs"):
                self.report.write_bytes(modified)
                self.replay()

    def test_pins_are_external_distinct_and_exact(self):
        original = self.trust.read_bytes()
        same = json.loads(original)["A"]
        for raw in (b"{}", witness.encode({"A": same, "B": same}), original.replace(b'"B":', b'"A":'),
                    original.replace(b'"A":', b'"A":"x","A":'),
                    original.replace(b'"A":', b'"B":').replace(b',"B":', b',"A":')):
            self.trust.write_bytes(raw)
            with self.assertRaises(witness.Disagreement):
                self.replay()
        with self.assertRaisesRegex(witness.Disagreement, "external"):
            witness.load_inputs(self.folder, self.report)
        self.assertFalse(self.backends["A"].called)

    def test_inventory_and_bounds(self):
        directory = self.folder / "A"
        extra = directory / "UNTRUSTED"
        extra.touch()
        with self.assertRaisesRegex(witness.Disagreement, "^inventory differs$"):
            self.replay()
        extra.unlink()
        signature = directory / "manifest.sig"
        signature.unlink()
        with self.assertRaises(witness.Disagreement):
            self.replay()
        signature.symlink_to(PUBLIC / "archive/A/manifest.sig")
        with self.assertRaises(witness.Disagreement):
            self.replay()
        signature.unlink()
        for length in (3308, 3310):
            signature.write_bytes(b"x" * length)
            with self.assertRaises(witness.Disagreement):
                self.replay()

    def test_parser_after_signature(self):
        pins, bundles = witness.load_inputs(self.folder, self.trust)
        files = bundles["A"]
        raw = files["manifest.txt"]
        for malformed in (raw.upper(), raw[:-1], raw + b"\n", raw.replace(b"  ", b" *"),
                          raw.replace(b"sample.txt", b"../foo.txt"), b"g" + raw[1:]):
            files["manifest.txt"] = malformed
            row = witness.evaluate(witness.plan()["rows"][0], files, pins["A"], lambda *_: True)
            self.assertEqual(row["observed"]["first_failure"], "MANIFEST_FORMAT")
        files["extra"] = b""
        row = witness.evaluate(witness.plan()["rows"][0], files, pins["A"], None)
        self.assertEqual(row["observed"]["first_failure"], "FILENAME_POLICY")

    def test_errors_never_satisfy_rejection(self):
        for bad, message in ((0, "malformed"), (None, "malformed"), (TimeoutError(), "provider execution"),
                             (NotImplementedError(), "unsupported"), (True, "observed PAYLOAD_DIGEST")):
            # A's first changed manifest comes after the controls, original and changed payload.
            self.backends["A"] = Mock(side_effect=[True, False, True, True, bad, True, True, False])
            with self.assertRaisesRegex(witness.Disagreement, "AA.changed-manifest " + message):
                self.replay()
            self.assertEqual(self.backends["A"].call_count, 8)

    def test_controls_and_versions(self):
        self.backends["A"] = Mock(return_value=True)
        with self.assertRaisesRegex(witness.Disagreement, "control differs"):
            self.replay()
        with self.assertRaisesRegex(witness.Disagreement, "vector set differs"):
            witness.controls(self.report, self.backends)
        with patch.object(witness, "version", return_value="0"):
            with self.assertRaisesRegex(witness.Disagreement, "unsupported provider version"):
                witness.providers()
