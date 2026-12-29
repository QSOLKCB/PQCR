"""PQCR-002 public receipt checks and isolated failure probes. No providers required."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kem"))
import study
import worker


RECORD = ROOT / "evidence/PQCR-002"
DIGEST = "5db7c6292a4c72ff971f4b0e495c14441bae6c4a2071fd1af3fdd99e7c06871d"
SENTINEL = b"SECRET-MUST-STAY-IN-WORKER".ljust(32, b"!")
PUBLIC = b"P" * 1184
CIPHERTEXT = b"C" * 1088


class WorkerTests(unittest.TestCase):
    def test_guards_stop_before_provider(self):
        decrypt = Mock()
        encrypt = Mock(return_value=(CIPHERTEXT, SENTINEL))
        for case, expected in (("short-key", "KEY_LENGTH"), ("wrong-format", "FORMAT"),
                               ("short-ciphertext", "CIPHERTEXT_LENGTH")):
            result = worker.exchange(lambda: (PUBLIC, decrypt), encrypt, case)
            self.assertEqual(result, (expected, ()))
        self.assertEqual(encrypt.call_count, 1)
        decrypt.assert_not_called()

    def test_malformed_provider_bytes_are_never_guard_successes(self):
        for case, public, ct, value in (
                ("short-key", PUBLIC[:-1], CIPHERTEXT, SENTINEL),
                ("short-ciphertext", PUBLIC, CIPHERTEXT[:-1], SENTINEL),
                ("changed-ciphertext", PUBLIC, CIPHERTEXT, SENTINEL[:-1])):
            with self.subTest(case=case), self.assertRaises(worker.InvalidOutput):
                worker.exchange(lambda: (public, None), lambda key: (ct, value), case)

    def test_original_and_mutations(self):
        def generate():
            return PUBLIC, lambda ct: SENTINEL if ct == CIPHERTEXT else b"?" * 32

        def encapsulate(key):
            return CIPHERTEXT, SENTINEL

        with patch.object(worker, "adapter", return_value=(generate, encapsulate)):
            for case, expected in (("original", b"AGREED"), ("changed-ciphertext", b"DISAGREED")):
                response = worker.response("AB", case)
                self.assertEqual(response.split()[0], expected)
                self.assertNotIn(SENTINEL, response)
                self.assertNotIn(SENTINEL.hex().encode(), response)
                self.assertNotIn(hashlib.sha256(SENTINEL).hexdigest().encode(), response)
                self.assertNotIn(PUBLIC, response)
            self.assertEqual(worker.response("AB", "wrong-key"), b"MALFORMED_OUTPUT")
        pairs = Mock(side_effect=[generate(), (b"Q" * 1184, lambda ct: b"?" * 32)])
        verdict, refs = worker.exchange(pairs, encapsulate, "wrong-key")
        self.assertEqual(verdict, "DISAGREED")
        self.assertNotEqual(refs[0], refs[2])

    def test_worker_suppresses_native_and_python_diagnostics(self):
        # Load the stand-in before worker.main redirects both file descriptors.
        code = """
import os, sys
sys.path.insert(0, sys.argv.pop(1))
import worker
def noisy():
    os.write(1, b'SENTINEL')
    os.write(2, b'SENTINEL')
    print('SENTINEL')
    raise RuntimeError('SENTINEL')
worker.adapter = lambda name: (noisy, None)
worker.main()
"""
        call = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(ROOT / "kem"),
                               "AB", "original"], capture_output=True)
        self.assertEqual((call.returncode, call.stdout, call.stderr), (0, b"PROVIDER_ERROR", b""))

    def test_wrong_version_and_missing_provider(self):
        with patch.object(worker, "version", return_value="0"):
            for direction in ("AB", "BA"):
                self.assertEqual(worker.perform(direction, "original"), ("UNSUPPORTED", ()))
        self.assertEqual(worker.perform("--", "provider-unavailable"), ("UNSUPPORTED", ()))
        with patch.object(worker, "adapter", side_effect=ImportError("SENTINEL")):
            self.assertEqual(worker.perform("BA", "original"), ("UNSUPPORTED", ()))
        self.assertEqual(worker.perform("--", "harness-failure"), ("HARNESS_ERROR", ()))

    def test_untrusted_responses_and_worker_exit(self):
        for raw, code, expected in ((SENTINEL, 0, "MALFORMED_OUTPUT"),
                                    (b"DISAGREED", 0, "MALFORMED_OUTPUT"),
                                    (b"AGREED " + b"x" * 300, 0, "MALFORMED_OUTPUT"),
                                    (b"KEY_LENGTH", 0, "MALFORMED_OUTPUT"),
                                    (SENTINEL, 1, "WORKER_FAILED")):
            call = subprocess.CompletedProcess([], code, raw)
            with patch.object(study.subprocess, "run", return_value=call) as invoke:
                observed = study.invoke("AB", "changed-ciphertext")
                self.assertEqual(observed, {"outcome": expected, "public": {}})
                args, options = invoke.call_args
                self.assertEqual(args[0][4:], ["AB", "changed-ciphertext"])
                self.assertEqual(options["stderr"], subprocess.DEVNULL)
                self.assertEqual(options["env"], {})
        with patch.object(study.subprocess, "run", side_effect=subprocess.TimeoutExpired([], 1)):
            self.assertEqual(study.invoke("AB", "wrong-key")["outcome"], "TIMEOUT")


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.file = self.folder / "report.json"
        self.raw = (RECORD / "report.json").read_bytes()

    def test_retained_roles_and_outcomes(self):
        data, _ = study.verify(RECORD, DIGEST)
        self.assertEqual(data["summary"]["matched"], 24)
        rows = data["rows"]
        self.assertEqual(len({r["id"] for r in rows}), 24)
        self.assertEqual(len(data["injected_probes"]), 2)
        for direction in ("AA", "BB", "AB", "BA"):
            group = [r for r in rows if r["key_generator"] + r["encapsulator"] == direction]
            self.assertTrue(all(r["decapsulator"] == direction[0] for r in group))
            self.assertEqual([r["observed"]["outcome"] for r in group],
                             ["AGREED", "DISAGREED", "DISAGREED", "KEY_LENGTH",
                              "CIPHERTEXT_LENGTH", "FORMAT"])
        self.assertEqual([r["observed"]["outcome"] for r in data["injected_probes"]],
                         ["UNSUPPORTED", "HARNESS_ERROR"])

    def test_rehashed_inconsistent_claims(self):
        for change in (
                lambda r: r.update(secret="SENTINEL"),
                lambda r: r["rows"].pop(),
                lambda r: r["rows"].reverse(),
                lambda r: r["rows"].__setitem__(2, r["rows"][0]),
                lambda r: r["rows"][0].update(encapsulator="B"),
                lambda r: r["rows"][0]["observed"].update(outcome="DISAGREED"),
                lambda r: r["rows"][1]["observed"].update(outcome="PROVIDER_ERROR"),
                lambda r: r["rows"][2]["observed"]["public"].update(ciphertext_sha256="SENTINEL"),
                lambda r: r["rows"][0]["observed"]["public"].update(private="SENTINEL"),
                lambda r: r["required_providers"].update(A="unknown"),
                lambda r: r["summary"].update(matched=23),
                lambda r: r["injected_probes"].pop()):
            data = json.loads(self.raw)
            change(data)
            raw = study.canonical(data)
            self.file.write_bytes(raw)
            with self.assertRaises(study.CheckError):
                study.verify(self.folder, hashlib.sha256(raw).hexdigest())

    def test_closed_inventory_and_exact_bytes(self):
        self.file.write_bytes(self.raw)
        with self.assertRaises(study.CheckError):
            study.verify(self.folder, "0" * 64)
        extra = self.folder / "SENTINEL"
        extra.touch()
        with self.assertRaises(study.CheckError):
            study.verify(self.folder, DIGEST)
        extra.unlink()
        self.file.write_bytes(self.raw + b"\n")
        with self.assertRaises(study.CheckError):
            study.verify(self.folder, hashlib.sha256(self.file.read_bytes()).hexdigest())
        self.file.unlink()
        self.file.symlink_to(RECORD / "report.json")
        with self.assertRaises(study.CheckError):
            study.verify(self.folder, DIGEST)

    def test_preserve_failures_and_continue_other_directions(self):
        data = json.loads(self.raw)
        values = [deepcopy(r["observed"]) for r in data["rows"] + data["injected_probes"]]
        values[0]["outcome"] = "DISAGREED"
        values[1] = {"outcome": "PROVIDER_ERROR", "public": {}}
        values[2] = {"outcome": "UNSUPPORTED", "public": {}}
        target = self.folder / "new"
        with patch.object(study, "invoke", side_effect=values):
            report, digest = study.run(target)
        self.assertEqual(report["summary"], dict(planned=24, matched=21, mismatched=1,
                                               execution_error=1, unsupported=1, unexecuted=0))
        self.assertEqual(study.verify(target, digest)[0], report)
        with self.assertRaises(FileExistsError):
            study.run(target)
        result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "kem/study.py"),
                                 "verify", str(target), "--sha256", digest], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["summary"]["matched"], 21)
