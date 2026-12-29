"""Offline controls for the detached PQCR-204 collector and returned records."""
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
from pqcr import profiles
from pqcr.receipt import canonical
from terrain import study as t

DATA = ROOT / "evidence/PQCR-204"


def saved(name):
    return json.loads((DATA / f"{name}.json").read_bytes())


class TerrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "restored"
        inventory, reference = t.prepare(t.ZIP, cls.root)
        registry = profiles.registry(cls.root / "profiles", cls.root)
        protocol = t.replay(cls.root, registry, reference)
        cls.context = (inventory, protocol, registry, reference)
        cls.control = saved("control")

    def rebuild(self, data):
        r = data["receipt"]
        return t.record(r["run_id"], r["operator"], r["operator_kind"], r["host"],
                        *self.context, data["attempts"])

    def test_retained_controls_and_all_outcomes(self):
        for name, terrain, category in (("control", "CONTROL", t.MATCH),
                                        ("blocked", "CONTROL", t.UNKNOWN),
                                        ("arm64", "TARGET", t.MATCH)):
            data = saved(name)
            self.assertEqual(data, self.rebuild(data))
            receipt = data["receipt"]
            self.assertEqual(receipt["terrain"], terrain)
            self.assertEqual(receipt["summary"][category], 76)
            self.assertEqual(len({row["id"] for row in data["cases"]}), 76)
            self.assertEqual(receipt["independence"], "UNVERIFIED")
            self.assertEqual(receipt["protocol"], self.control["receipt"]["protocol"])
            self.assertEqual(receipt["package"], self.control["receipt"]["package"])
            self.assertEqual(receipt["package"]["history"][0]["outcome"], "UNSUPPORTED")
            self.assertEqual(receipt["package"]["history"][1]["corrects"],
                             receipt["package"]["history"][0]["identity"])
        for pair in saved("arm64")["cbom"]["native_vs_x86"].values():
            self.assertEqual(pair, {"A": "DIFFERENT", "B": "DIFFERENT"})

    def test_host_and_automation_are_separate(self):
        data = deepcopy(self.control)
        data["receipt"]["host"]["machine"] = "aarch64"
        with self.assertRaises(ValueError):
            self.rebuild(data)
        target = saved("arm64")
        target["receipt"]["operator_kind"] = "OPERATOR_DECLARED"
        self.assertEqual(self.rebuild(target)["receipt"]["independence"], "UNVERIFIED")
        self.assertEqual(t.terrain(dict(t.TARGET, version="22.04", python="3.12.3")), "OTHER")

    def test_pin_before_decode_or_dispatch(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = folder / "incoming.zip"
            bad.write_bytes(t.ZIP.read_bytes()[:-1])
            with patch.object(t.pkg, "unpack", side_effect=AssertionError), self.assertRaisesRegex(
                    ValueError, "TRANSPORT_PIN"):
                t.prepare(bad, folder / "restore")
            self.assertFalse((folder / "restore").exists())

    def test_altered_and_rehashed_records(self):
        for field in ("summary", "protocol", "history", "native", "duplicate", "private", "timing"):
            with self.subTest(field=field), TemporaryDirectory() as tmp:
                data = deepcopy(self.control)
                r = data["receipt"]
                if field == "summary":
                    r["summary"][t.MATCH] = 77
                elif field == "protocol":
                    r["protocol"]["archive-v1"]["rows_sha256"] = "a" * 64
                elif field == "history":
                    r["package"]["history"][1]["corrects"] = None
                elif field == "native":
                    data["cbom"]["native_vs_x86"][t.KEM]["B"] = "DIFFERENT"
                elif field == "duplicate":
                    data["cases"][1] = data["cases"][0]
                elif field == "private":
                    data["attempts"][t.KEM]["observation"]["secret"] = "SENTINEL"
                else:
                    data["timings"] = [1]
                del r["receipt_identity"]
                r["receipt_identity"] = t.digest(b"PQCR/terrain/v1\0" + canonical(r))
                path = Path(tmp) / "copy"
                raw = canonical(data)
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    t.audit(path, t.digest(raw), self.context)

    def test_different_live_outcome_keeps_protocol_result(self):
        data = deepcopy(self.control)
        data["attempts"][t.KEM]["observation"]["outcomes"][12] = "DISAGREED"
        report = self.rebuild(data)["receipt"]
        self.assertEqual(report["summary"][t.DIFFERENT], 1)
        self.assertEqual(report["summary"][t.MATCH], 75)
        self.assertEqual(report["protocol"], self.control["receipt"]["protocol"])
        self.assertEqual(report["status"], "INCOMPLETE_OR_DIFFERENT")

    def test_guard_and_capability_constraints(self):
        for invalid in ([], ["AGREED"] * 24, ["SENTINEL"] * 24):
            data = deepcopy(self.control)
            data["attempts"][t.KEM]["observation"]["outcomes"] = invalid
            with self.assertRaises(ValueError):
                self.rebuild(data)
        data = deepcopy(self.control)
        kem = data["attempts"][t.KEM]["observation"]
        kem["providers"]["A"] = "UNSUPPORTED"
        with self.assertRaises(ValueError):
            self.rebuild(data)
        for i in [*range(6), *range(12, 24)]:
            kem["outcomes"][i] = "UNSUPPORTED"
        self.assertEqual(self.rebuild(data)["receipt"]["summary"][t.UNSUPPORTED], 18)

    def test_worker_failures_and_blocked_profiles(self):
        data = deepcopy(self.control)
        data["attempts"]["archive-v2"] = {"error": "TIMEOUT"}
        data["attempts"][t.KEM] = {"error": "INTERPRETER_UNAVAILABLE"}
        counts = self.rebuild(data)["receipt"]["summary"]
        self.assertEqual((counts[t.MATCH], counts[t.FAILED], counts[t.UNKNOWN]), (20, 32, 24))
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"SENTINEL")):
            self.assertEqual(t.attempt("python", self.root, t.KEM, {}, [], {}),
                             {"error": "MALFORMED_OUTPUT"})

    def test_detached_cli_recheck_and_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dest = folder / "kit"
            subprocess.run(["sh", "terrain/handoff.sh", dest], cwd=ROOT, check=True)
            self.assertFalse((dest / "src").exists())
            cmd = [sys.executable, "-I", "-B", "-S", dest / "terrain/study.py"]
            path = folder / "operator.json"
            def call(*args):
                return subprocess.run([*cmd, *args], cwd=folder, capture_output=True)
            args = ["run", path, "--operator", "tester"]
            self.assertEqual(call(*args).returncode, 1)
            raw = path.read_bytes()
            self.assertEqual(call(*args).returncode, 2)
            self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(call("verify", path, "--sha256", t.digest(raw)).returncode, 1)
            self.assertEqual(call("verify", path, "--sha256", "0" * 64).returncode, 2)
            link = folder / "link"
            link.symlink_to(path)
            self.assertEqual(call("verify", link, "--sha256", t.digest(raw)).returncode, 2)
