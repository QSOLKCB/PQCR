"""PQCR-202A regression controls. CI separately reruns the entire schedule."""
from collections import Counter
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
from scripts import long_haul as h

pkg = h.pkg
PIN = "c7a305ef300fcf966e2d938e5f35bacb2d0fd2c4a14732e458d1cba89dd059af"


class EnduranceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trial = h.Trial()
        cls.data = (h.RETAINED / h.LOG).read_bytes()
        cls.lines = cls.data.splitlines(keepends=True)

    def test_retained_schedule(self):
        schedule = list(h.schedule())
        self.assertEqual(len(schedule), len(set(schedule)))
        self.assertEqual(Counter(lane for lane, _ in schedule), h.LIMITS)
        self.assertEqual(len(self.lines), 3300)
        self.assertEqual(pkg.digest(self.data), PIN)
        result = h.check(h.RETAINED)
        self.assertEqual(result["status"], "QUALIFIED")
        self.assertEqual(result["passed"], 3200)
        self.assertEqual(result["matched"], h.LIMITS)
        self.assertEqual(result["distinct_mutations_rejected"], 100)
        self.assertEqual(result["recovered_by_mode"], {m: 25 for m in h.MODES})
        self.assertFalse(any(result["issues"].values()))

    def test_record_inventory_and_exact_order(self):
        for data in [self.data[:-1], self.data + self.lines[0], b"".join(self.lines[1:]),
                     self.lines[0] + self.data, self.data.replace(b'"lane"', b'"lane" ', 1),
                     self.data.replace(b'"cycle":1,', b'"cycle":1,"cycle":1,', 1)]:
            with self.assertRaises(pkg.Invalid):
                h.assess(self.trial, data)

    def test_recovery_requires_both_attempts_in_order(self):
        retry = next(i for i, line in enumerate(self.lines) if b'"attempt":2' in line)
        for index in (retry - 1, retry):
            with self.assertRaises(pkg.Invalid):
                h.assess(self.trial, b"".join(self.lines[:index] + self.lines[index + 1:]))
        lines = self.lines.copy()
        failed = json.loads(lines[retry - 1])
        failed["result"]["exit_code"] = 0
        lines[retry - 1] = pkg.encode(failed) + b"\n"
        result = h.assess(self.trial, b"".join(lines))
        self.assertEqual(result["passed"], 3199)
        self.assertEqual(result["first_failure"]["attempt"], 1)
        self.assertEqual(result["matched"]["recovery"], 99)

    def test_gate_categories_and_first_failure(self):
        lines = self.lines.copy()
        for lane, field, value in (("transfer", "restored", "0" * 64),
                                   ("mutation", "verdict", "ACCEPTED"),
                                   ("parity", "stages", [])):
            idx = next(i for i, line in enumerate(lines) if json.loads(line)["lane"] == lane)
            record = json.loads(lines[idx])
            record["result"][field] = value
            lines[idx] = pkg.encode(record) + b"\n"
        result = h.assess(self.trial, b"".join(lines))
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["passed"], 3197)
        self.assertEqual(result["first_failure"]["cycle"], 2)
        self.assertEqual(result["issues"], {"silent_loss": 1, "undeclared_acceptance": 1,
                                            "unexplained_drift": 1})

    def test_resealed_summary_cannot_promote_drift(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "copy"
            shutil.copytree(h.RETAINED, root)
            path = root / h.LOG
            data = self.data.replace(b'"checkpoint":1,', b'"checkpoint":1.0,', 1)
            self.assertNotEqual(data, self.data)
            path.write_bytes(data)
            summary = root / "summary.json"
            obj = json.loads(summary.read_bytes())
            obj["log_sha256"] = pkg.digest(data)
            summary.write_bytes(pkg.encode(obj) + b"\n")
            with self.assertRaisesRegex(pkg.Invalid, "SUMMARY"):
                h.check(root)
            summary.write_bytes(pkg.encode(h.assess(self.trial, data)) + b"\n")
            result = subprocess.run([sys.executable, "-I", "-B", "-S", h.__file__, "check", root],
                                    cwd=tmp, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["status"], "FAILED")

    def test_fresh_directory_and_links(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileExistsError):
                h.qualify(root)
            (root / h.LOG).symlink_to(h.RETAINED / h.LOG)
            shutil.copyfile(h.RETAINED / "summary.json", root / "summary.json")
            with self.assertRaisesRegex(pkg.Invalid, "LINK"):
                h.check(root)
            (root / "extra").touch()
            with self.assertRaisesRegex(pkg.Invalid, "INVENTORY"):
                h.check(root)

    def test_real_checkpoints_and_package_operations(self):
        for lane in h.LIMITS:
            for sample in range(1, 5):
                records = []
                self.trial.exercise(lane, sample, records.append)
                self.assertEqual(records, self.trial.expected(lane, sample))
        self.assertEqual(pkg.digest(h.SOURCE.read_bytes()), h.PIN)

    def test_all_ten_mutations_reach_their_expected_stage(self):
        for sample, variant in enumerate(h.HISTORY, 1):
            files = h.mutate(self.trial.files, sample)
            reason = h.REJECTIONS.get(variant, "SOURCE_BYTES")
            with self.subTest(variant=variant), self.assertRaisesRegex(pkg.Invalid, reason):
                pkg.verify(files)

    def test_harness_errors_are_redacted_and_later_work_continues(self):
        from io import BytesIO
        output = BytesIO()
        with patch.object(h, "schedule", return_value=[("mutation", 1), ("construct", 2)]), \
                patch.object(h, "mutate", side_effect=OSError("SECRET_SENTINEL")):
            h.execute(self.trial, output)
        self.assertNotIn(b"SENTINEL", output.getvalue())
        first, second = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(first["result"], {"error": "OSError"})
        self.assertEqual(second["result"]["archive"], h.PIN)
