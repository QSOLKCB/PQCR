"""Offline regression controls for PQCR-200A."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from capsule import verify as capsule


class CapsuleTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def restore(self):
        with ZipFile(capsule.SOURCE) as archive:
            archive.extractall(self.tmp)
        return self.tmp / "PQCR-v1.0.0"

    def test_proposals_and_historical_evidence_unchanged(self):
        proposal = ROOT / "docs/archive/PQCR_V2_ROADMAP.md"
        self.assertEqual(sha256(proposal.read_bytes()).hexdigest(),
                         "e7f58e73735a903cab0392b10ea580c3ec0bee28058212dee9fa5ded221dff15")
        root = self.restore()
        for name in ["docs/archive/PQCR_ADVANCED_PLAN.md", "evidence", "tests/fixtures", "tests/vectors"]:
            base = root / name
            for path in base.rglob("*") if base.is_dir() else [base]:
                if path.is_file():
                    current = ROOT / path.relative_to(root)
                    self.assertFalse(current.is_symlink())
                    self.assertEqual(current.read_bytes(), path.read_bytes(), path.name)

    def test_source_rejected_before_unpack_or_execution(self):
        bad = self.tmp / "bad.zip"
        link = self.tmp / "link.zip"
        link.symlink_to(capsule.SOURCE)
        data = capsule.SOURCE.read_bytes()
        with patch.object(capsule, "child") as child, patch.object(capsule, "ZipFile") as unpack:
            for content in (data[:-1], data + b"x", data[:-1] + bytes([data[-1] ^ 1])):
                bad.write_bytes(content)
                with self.assertRaisesRegex(ValueError, "source pin"):
                    capsule.verify(bad)
            for path in (link, self.tmp / "missing"):
                with self.assertRaises(ValueError):
                    capsule.verify(path)
            unpack.assert_not_called()
            child.assert_not_called()

    def test_inventory_drift(self):
        root = self.restore()
        sums = (capsule.DATA / "SHA256SUMS").read_bytes()
        self.assertEqual(capsule.inventory(root, sums), 129)
        path = root / "README.md"
        original = path.read_bytes()
        for change in ("extra", "missing", "renamed", "modified", "symlink"):
            with self.subTest(change=change):
                extra = root / "new"
                if change == "extra":
                    extra.write_bytes(original)
                elif change == "missing":
                    path.unlink()
                elif change == "renamed":
                    path.rename(extra)
                elif change == "modified":
                    path.write_bytes(original + b"x")
                else:
                    path.unlink()
                    path.symlink_to(ROOT / "README.md")
                with self.assertRaises(ValueError):
                    capsule.inventory(root, sums)
                extra.unlink(missing_ok=True)
                path.unlink(missing_ok=True)
                path.write_bytes(original)

    def test_record_and_report_drift(self):
        root = self.restore()
        store = root / "evidence/PQCR-006/records"
        old = store / (capsule.RECORDS["R1a"] + ".json")
        replacement = store / (capsule.RECORDS["R1b"] + ".json")
        saved = old.read_bytes()
        old.unlink()
        with self.assertRaisesRegex(ValueError, "record inventory"):
            capsule.audit(root, self.tmp / "kit")
        old.write_bytes(saved)
        obj = json.loads(replacement.read_bytes())
        obj["metadata"]["corrects"] = None
        replacement.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "R1b"):
            capsule.audit(root, self.tmp / "kit2")
        (root / "evidence/PQCR-001A/archive/report.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "report"):
            capsule.audit(root, self.tmp / "kit3")

    def test_audit_exit_is_part_of_result(self):
        root = self.restore()
        data = json.loads((capsule.DATA / "result.json").read_bytes())["records"]
        for fault in ("R1a", "R1b", "R2", "R3"):
            calls = [subprocess.CompletedProcess([], 0)]
            for name, record in data.items():
                code = record["exit_code"] ^ int(fault == name)
                calls.append(subprocess.CompletedProcess([], code, json.dumps(record)))
            with patch.object(capsule, "child", side_effect=calls):
                with self.assertRaisesRegex(ValueError, fault + " audit exit"):
                    capsule.audit(root, self.tmp / fault)

    def test_legacy_suite_needs_all_110_passes(self):
        tests = self.tmp / "tests"
        tests.mkdir()
        for count, body in [(109, "pass"), (111, "pass"), (110, "self.skipTest('test')"),
                            (110, "self.fail()"), (110, "pass")]:
            (tests / "test_stub.py").write_text(
                "import unittest\nclass Suite(unittest.TestCase):\n" +
                "".join(f"    def test_{i}(self): {body}\n" for i in range(count)))
            if (count, body) == (110, "pass"):
                self.assertEqual(capsule.regression(self.tmp), 110)
            else:
                with self.assertRaisesRegex(ValueError, "legacy suite"):
                    capsule.regression(self.tmp)

    def test_detached_cli_and_bad_inventory_pin(self):
        script = self.tmp / "capsule/verify.py"
        script.parent.mkdir()
        shutil.copyfile(capsule.__file__, script)
        data = self.tmp / "evidence/PQCR-200A"
        data.mkdir(parents=True)
        sums = data / "SHA256SUMS"
        shutil.copyfile(capsule.DATA / sums.name, sums)
        cmd = [sys.executable, "-I", "-B", "-S", script, "--source", capsule.SOURCE]
        result = subprocess.run(cmd, cwd=data, capture_output=True, check=True)
        self.assertEqual(result.stdout, (capsule.DATA / "result.json").read_bytes())
        sums.write_bytes(b"changed")
        failed = subprocess.run(cmd, cwd=data, capture_output=True)
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stdout, b"")
        self.assertIn(b"inventory pin", failed.stderr)
