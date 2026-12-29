"""PQCR-206 public handoff, evidence and correction controls. No providers required."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from durable import study as d
from pqcr.receipt import canonical

DATA = ROOT / "evidence/PQCR-206"


def load(name):
    return json.loads((DATA / name).read_bytes())


class DurableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.tmp = Path(tmp.name)
        cls.incoming = cls.tmp / "incoming"
        d.stage(cls.incoming)
        with patch.object(sys, "path", sys.path.copy()):
            cls.context = d.setup(cls.tmp / "verified")
        cls.blocked = load("blocked.json")
        cls.corrected = load("corrected.json")
        cls.parent = d.digest(canonical(cls.blocked)), cls.blocked["receipt"]

    def cli(self, *args):
        return subprocess.run([sys.executable, "-I", "-B", "-S", self.incoming / d.ENTRY, *args],
                              cwd=self.tmp, capture_output=True, timeout=90)

    def test_retained_set_without_live_execution(self):
        result = d.check()
        self.assertEqual(result["transfer"]["files"], 12)
        self.assertEqual(result["hygiene"], dict(undeclared_members=0, sentinel_findings=0, returns_scanned=3))
        audit, blocked, corrected = result["returns"]
        self.assertEqual((audit["status"], audit["requested"]), ("AUDIT_ONLY", []))
        self.assertEqual((audit["runs"], audit["history"]), (6, 4))
        self.assertEqual(blocked["live"]["UNRESOLVED"], 76)
        self.assertEqual(corrected["correction"]["parent_sha256"], blocked["record_sha256"])
        self.assertEqual(corrected["live"]["SUPPORTED_AND_MATCHED"], 76)
        self.assertTrue(all(r["independence"] == "UNVERIFIED" for r in result["returns"]))

    def test_closed_handoff_and_nested_links(self):
        copy = self.tmp / "copy"
        d.stage(copy)
        with self.assertRaises(FileExistsError):
            d.stage(copy)
        extra = copy / "terrain/__init__.py"
        extra.write_text("raise SystemExit(0)")
        with self.assertRaises(ValueError):
            d.inventory(copy, True)
        extra.unlink()
        lock = copy / "terrain/x86_64.txt"
        lock.unlink()
        with self.assertRaises(ValueError):
            d.inventory(copy, True)
        lock.symlink_to(ROOT / "terrain/x86_64.txt")
        with self.assertRaises(ValueError):
            d.inventory(copy, True)

    def test_bad_zip_and_altered_helper_stop_before_import(self):
        for name in (d.ZIP, "terrain/study.py"):
            path = self.incoming / name
            old = path.read_bytes()
            try:
                path.write_bytes(old + b"\nraise SystemExit(0) # PRIVATE")
                result = self.cli("run", "should-not-exist", "--operator", "local")
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b"PRIVATE", result.stdout + result.stderr)
                self.assertFalse((self.tmp / "should-not-exist").exists())
            finally:
                path.write_bytes(old)

    def test_select_one_profile_and_recheck_from_outside(self):
        out = self.tmp / "subset.json"
        args = ("run", out, "--operator", "tester", "--profile", "archive-v2")
        result = self.cli(*args)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["live"]["UNRESOLVED"], 32)
        raw = out.read_bytes()
        verified = self.cli("verify", out, "--sha256", d.digest(raw))
        self.assertEqual((verified.returncode, verified.stdout), (1, result.stdout))
        self.assertEqual(self.cli(*args).returncode, 2)
        self.assertEqual(out.read_bytes(), raw)
        self.assertEqual(d.digest((self.incoming / d.ZIP).read_bytes()), d.PINS[d.ZIP])

    def test_transfer_pin_precedes_decode(self):
        with patch("pqcr.receipt.parse", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                d.verify(self.context, DATA / "corrected.json", "0" * 64, self.parent)

    def test_parent_is_required_and_checked(self):
        path = DATA / "corrected.json"
        pin = d.digest(path.read_bytes())
        self.assertEqual(self.cli("verify", path, "--sha256", pin).returncode, 2)
        wrong = DATA / "audit.json"
        for parent, supplied in ((wrong, self.parent[0]), (wrong, d.digest(wrong.read_bytes())),
                                 (path, pin)):
            with self.subTest(parent=parent, pin=supplied):
                result = self.cli("verify", path, "--sha256", pin, "--parent", parent,
                                  "--parent-sha256", supplied)
                self.assertEqual(result.returncode, 2)

    def test_rehashed_mutations(self):
        path = self.tmp / "changed.json"
        for keys, value in (
                (("receipt", "schema"), "pqcr.replay.v3"),
                (("receipt", "canonicalization"), "unknown"),
                (("receipt", "independence"), "VERIFIED"),
                (("receipt", "package", "assurance"), "VERIFIED"),
                (("receipt", "package", "history", 1, "corrects"), None),
                (("receipt", "requested"), ["archive-v1"]),
                (("receipt", "operator"), "different"),
                (("receipt", "correction", "reason"), "unstated"),
                (("receipt", "run_id"), self.parent[1]["run_id"]),
                (("receipt", "correction", "parent_sha256"), "0" * 64),
                (("receipt", "summary", "SUPPORTED_AND_MATCHED"), 75),
                (("cbom", "profile_identities", "archive-v1"), "0" * 64),
                (("cases", 0, "classification"), "UNRESOLVED"),
                (("attempts", "ML-KEM-768", "observation", "extra"), "PRIVATE")):
            obj = deepcopy(self.corrected)
            item = obj
            for key in keys[:-1]:
                item = item[key]
            item[keys[-1]] = value
            r = obj["receipt"]
            r["cbom_sha256"] = d.digest(canonical(obj["cbom"]))
            r["cases_sha256"] = d.digest(canonical(obj["cases"]))
            del r["receipt_identity"]
            r["receipt_identity"] = d.digest(b"PQCR/replay/v2\0" + canonical(r))
            data = canonical(obj)
            path.write_bytes(data)
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                d.verify(self.context, path, d.digest(data), self.parent)

    def test_profile_selection_and_noncanonical_inputs(self):
        for names in (["archive-v2", "archive-v2"], ["unknown"]):
            with self.assertRaises(ValueError):
                d.plan(names)
        raw = canonical(self.blocked)
        path = self.tmp / "drift"
        for data in (raw + b"\n", b'{"attempts":{},' + raw[1:], b" " * 65537):
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                d.verify(self.context, path, d.digest(data))

    def test_distinct_failure_categories_and_later_results(self):
        attempts = deepcopy(self.corrected["attempts"])
        attempts["archive-v1"] = dict(error="TIMEOUT")
        attempts["archive-v2"] = dict(error="INTERPRETER_UNAVAILABLE")
        attempts["ML-KEM-768"]["observation"]["outcomes"][:2] = ["DISAGREED", "UNSUPPORTED"]
        obj = d.build(self.context, "a" * 32, "lab", "AUTOMATION", self.parent[1]["host"],
                      list(d.PROFILES), attempts)
        r = obj["receipt"]
        self.assertEqual(r["first_difference"]["observed"], "TIMEOUT")
        self.assertEqual(r["status"], "INCOMPLETE_OR_DIFFERENT")
        self.assertEqual(r["summary"], dict(EXECUTION_FAILED=20, UNRESOLVED=32,
                         SUPPORTED_BUT_DIFFERENT=1, EXPLICITLY_UNSUPPORTED=1, SUPPORTED_AND_MATCHED=22))

    def test_redaction_symlink_and_publication(self):
        out = self.tmp / "record"
        for token in (b"PQCR_SECRET_SENTINEL", b"PQCR_SHARED_SECRET_SENTINEL",
                      b"-----BEGIN PRIVATE KEY-----", b"github_pat_" + b"x" * 25):
            with self.assertRaises(ValueError):
                d.publish(out, token)
            self.assertFalse(out.exists())
        out.symlink_to(DATA / "audit.json")
        with self.assertRaises(ValueError):
            d.publish(out, b"test")
        with self.assertRaises(ValueError):
            d.read(out)
