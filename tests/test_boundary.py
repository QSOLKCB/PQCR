"""PQCR-205 retained evidence and harness tests without an Ada installation."""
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
from boundary import corpus, parity, policy


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.media = policy.release()
        cls.inputs = list(corpus.cases(cls.public))

    def test_pinned_release_links_and_all_classes(self):
        files = self.public.members
        self.assertEqual((len(files), sum(f.size for f in files)), (67, 606431))
        self.assertEqual(self.public.parents, (0, 1, 0, 0))
        self.assertEqual((len(self.media), sum(self.media.values())), (6, 66))
        self.assertEqual(Counter(f.role for f in files), dict.fromkeys(policy.ROLES, 1) |
                         dict(ordinary=45, fixture1=8, fixture2=8))
        self.assertEqual(policy.admit(self.public), "MODEL_PASS")
        by_id = {key: facts for key, facts, _ in self.inputs}
        for i, member in enumerate(files):
            for group in ("traversal", "oversize", "empty", "owner"):
                edited = by_id[f"{group}-{i}"]
                self.assertNotEqual(member, edited.members[i])
                self.assertEqual(sum(a != b for a, b in zip(files, edited.members)), 1)
            if member.owner:
                self.assertEqual(files[member.owner - 1].role, "profile" + member.role[-1])

    def test_exhaustive_corrections(self):
        graphs = {f.parents: policy.admit(f) for k, f, _ in self.inputs if k.startswith("graph-")}
        self.assertEqual(len(graphs), 625)
        self.assertEqual(Counter(graphs.values()), dict(MODEL_PASS=125, CORRECTION_CYCLE=500))
        self.assertEqual(graphs[2, 3, 4, 0], "MODEL_PASS")
        self.assertEqual(graphs[2, 3, 4, 1], "CORRECTION_CYCLE")
        self.assertEqual(graphs[2, 0, 4, 3], "CORRECTION_CYCLE")

    def test_first_failure_and_edges(self):
        self.assertEqual({len(f.members) for _, f, _ in self.inputs}, set(range(82)))
        self.assertEqual({sum(m.size for m in f.members) for k, f, _ in self.inputs
                          if k.startswith("total-")}, {1048575, 1048576, 1048577})
        self.assertEqual({f.members[-1].name[1] for k, f, _ in self.inputs
                          if k.startswith("octet-")}, set(range(256)))
        for key, facts, expected in self.inputs:
            self.assertEqual(policy.admit(facts), expected, key)

    def test_retained_evidence_without_ada(self):
        with patch.object(parity, "execute", side_effect=AssertionError):
            summary = parity.audit()
        self.assertIsNone(summary["first_failure"])
        self.assertEqual((summary["planned"], summary["matched"]), (1500, 1500))
        self.assertEqual(summary["expected"]["MODEL_PASS"], 469)
        self.assertEqual(set(summary["expected"]), set(policy.STAGES))

    def test_tampered_records_and_proof(self):
        with TemporaryDirectory() as tmp, patch.object(parity, "schedule", return_value=parity.schedule()):
            folder = Path(tmp) / "copy"
            shutil.copytree(parity.RETAINED, folder)
            raw = folder / "cases.tsv"
            summary = folder / "summary.json"
            raw.write_bytes(raw.read_bytes().replace(b"MODEL_PASS", b"HISTORY", 1))
            obj = json.loads(summary.read_bytes())
            obj["cases_sha256"] = parity.digest(raw.read_bytes())
            summary.write_bytes(parity.encode(obj))
            with self.assertRaisesRegex(ValueError, "DIFFERENTIAL"):
                parity.audit(folder)
            for path in (summary, raw):
                shutil.copyfile(parity.RETAINED / path.name, path)
            (folder / "gnatprove.txt").write_bytes(b"77/77")
            with self.assertRaisesRegex(ValueError, "TRANSCRIPT"):
                parity.audit(folder)
            (folder / "extra").touch()
            with self.assertRaisesRegex(ValueError, "INVENTORY"):
                parity.audit(folder)

    def test_malformed_batches_never_count_as_rejections(self):
        rows = [("bad", b"input", "HISTORY", "HISTORY")]
        correct = b"HISTORY\n"
        for status, out, err in ((1, correct, b""), (0, correct, b"noise"), (0, b"", b""),
                                 (0, correct * 2, b""), (0, b"HISTORY", b""),
                                 (0, b"secret\n", b""), (0, b"\xff\n", b"")):
            result = subprocess.CompletedProcess([], status, out, err)
            with patch.object(subprocess, "run", return_value=result):
                self.assertEqual(parity.execute("reader", rows), ["EXECUTION_ERROR"])
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("reader", 30)):
            self.assertEqual(parity.execute("reader", rows), ["EXECUTION_ERROR"])

    def test_wrong_stage_retains_later_results(self):
        rows = [("bad", b"x", "HISTORY", "HISTORY"), ("ok", b"y", "MODEL_PASS", "MODEL_PASS")]
        result, raw = parity.report(rows, {}, ["PROFILE_LINK", "MODEL_PASS"])
        self.assertEqual((result["first_failure"], result["mismatched"], result["matched"]),
                         ("bad", 1, 1))
        self.assertIn(b"HISTORY\tHISTORY\tPROFILE_LINK\n", raw)
        with self.assertRaises(ValueError):
            parity.report(rows, {}, ["HISTORY"])

    def test_cli_returns_failure_and_refuses_overwrite(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            cmd = [sys.executable, "-I", "-B", "-S", str(ROOT / "boundary/parity.py"),
                   "run", str(out), "--reader", str(out / "PRIVATE")]
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout)["execution_error"], 1500)
            self.assertNotIn(b"PRIVATE", proc.stderr + proc.stdout)
            raw = (out / "cases.tsv").read_bytes()
            self.assertNotIn(b"PRIVATE", raw)
            retry = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(retry.returncode, 2)
            self.assertEqual((out / "cases.tsv").read_bytes(), raw)
