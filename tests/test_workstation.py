"""Controls for the PQCR-205 and PQCR-206 workstation evidence."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import workstation as w


class WorkstationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = w.inventory(w.DATA)

    def test_detached_audit(self):
        with TemporaryDirectory() as folder:
            proc = subprocess.run([sys.executable, "-I", "-B", "-S", w.__file__, "check"],
                                  cwd=folder, capture_output=True, timeout=300)
        self.assertEqual((proc.returncode, proc.stderr), (0, b""))
        report = json.loads(proc.stdout)
        self.assertEqual((report["verified_files"], report["stages"]), (10, 20))
        self.assertEqual(report["operator"], "EmergentMonk")
        self.assertEqual(report["providers"], "NOT_RUN")
        self.assertEqual(report["boundary"]["matched"], 1500)
        self.assertEqual(report["durable"]["terrain"], "CONTROL")
        self.assertEqual(report["durable"]["live_matched"], 76)
        self.assertEqual(report["durable"]["blocked_unresolved"], 76)

    def test_archive_pin_precedes_tar_decoder(self):
        with patch.object(w.tarfile, "open", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                w.compare_archive(w.DATA / "proof.txt", self.files)

    def test_inventory_extra_missing_and_linked_members(self):
        with TemporaryDirectory() as folder:
            copy = Path(folder) / "data"
            shutil.copytree(w.DATA, copy)
            extra = copy / "parity/extra"
            extra.touch()
            with self.assertRaises(ValueError):
                w.inventory(copy)
            extra.unlink()
            path = copy / "audit.json"
            path.unlink()
            with self.assertRaises(ValueError):
                w.inventory(copy)
            path.symlink_to(w.DATA / "audit.json")
            with self.assertRaises(ValueError):
                w.inventory(copy)

    def test_modified_return_with_rebuilt_inventory(self):
        with TemporaryDirectory() as folder:
            copy = Path(folder) / "data"
            shutil.copytree(w.DATA, copy)
            altered = self.files["corrected.json"] + b"\n"
            (copy / "corrected.json").write_bytes(altered)
            sums = self.files["SHA256SUMS"].replace(w.RETURNS["corrected"].encode(),
                                                    w.digest(altered).encode())
            (copy / "SHA256SUMS").write_bytes(sums)
            with self.assertRaises(ValueError):
                w.inventory(copy)

    def test_proof_report_and_messages_must_agree(self):
        for key, before, after in (("gnatprove.out", b"77 ", b"76 "),
                                   ("proof.txt", b"admission.adb:", b"other.adb:"),
                                   ("proof.txt", b"PQCR205-END", b"EARLY-STOP")):
            files = self.files.copy()
            files[key] = files[key].replace(before, after, 1)
            with self.subTest(key=key, before=before), self.assertRaises(ValueError):
                w.check_proof(files)

    def test_wrong_exit_even_if_marked_ok(self):
        files = self.files.copy()
        files["status.tsv"] = files["status.tsv"].replace(b"blocked\t1\t1", b"blocked\t0\t0")
        with self.assertRaises(ValueError):
            w.check_run(files)

    def test_parent_replacement_stops_before_dispatch(self):
        files = dict(self.files)
        files["blocked.json"] = files["audit.json"]
        with TemporaryDirectory() as folder, patch.object(w.subprocess, "run", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                w.check_returns(files, Path(folder))
