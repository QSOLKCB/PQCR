"""PQCR-006 offline kit, comparison and correction tests. No live provider required."""

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replay"))
import build
import run

RELEASE = ROOT / "evidence/PQCR-006"
ZIP = RELEASE / "PQCR-006-v1.zip"
PIN = "2b65fa4d12b84fcb4b947c3e2f18bf6af87c81f18622cf23f865d936b4402f18"
HEAD = "a3db1b7d47a04bf0276f1086a5d664fde88d6b5dbd59a6aebde7572406401fff"
HOSTED = "6539040e38eb54e211166d99e37854ccfcb2c60cddf1fab6948f62457e81c798"
WORKSTATION = "08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827"


class ReplayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.kit = self.work / "kit"
        with zipfile.ZipFile(ZIP) as archive:
            archive.extractall(self.kit)
        run.check(self.kit, PIN)
        self.w = run.witness(self.kit)
        self.store = self.work / "records"
        shutil.copytree(RELEASE / "records", self.store)
        self.head = json.loads((self.store / (HEAD + ".json")).read_bytes())

    def cli(self, *args, pin=PIN):
        return subprocess.run([sys.executable, "-I", "-S", "-B", self.kit / "run.py",
                               "--sha256", pin, *args], cwd=self.work, capture_output=True, timeout=10)

    def test_exact_transfer_and_rebuild(self):
        self.assertEqual(build.build(), ZIP.read_bytes())
        self.assertEqual(run.digest(ZIP.read_bytes()),
                         "2e94197fb85326355ff0907134cc62ac0ba4165976ff3f83c923cb4518f0ab47")
        self.assertEqual((self.kit / "release.json").read_bytes(), (RELEASE / "release.json").read_bytes())
        self.assertEqual(self.cli("check").returncode, 0)

    def test_external_pin_before_import(self):
        (self.kit / "verify.py").write_text("open('executed', 'w').close()")
        manifest = self.kit / "release.json"
        obj = json.loads(manifest.read_bytes())
        for item in obj["members"]:
            if item["path"] == "verify.py":
                data = (self.kit / item["path"]).read_bytes()
                item.update(bytes=len(data), sha256=run.digest(data))
        manifest.write_bytes(run.encode(obj))
        self.assertEqual(self.cli("run", "out", "--operator", "test").returncode, 2)
        self.assertFalse((self.work / "executed").exists())
        self.assertFalse((self.work / "out").exists())

    def test_closed_inventory_and_redaction(self):
        extra = self.kit / "archive/A/private-sentinel"
        extra.write_bytes(b"private-sentinel")
        proc = self.cli("check")
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn(b"private-sentinel", proc.stdout + proc.stderr)
        extra.unlink()
        (self.kit / "pins.json").unlink()
        self.assertEqual(self.cli("check").returncode, 2)

    def test_nested_link_to_identical_files(self):
        folder = self.kit / "archive/B"
        folder.rename(self.work / "B")
        folder.symlink_to(self.work / "B")
        self.assertEqual(self.cli("check").returncode, 2)

    def test_replaced_signature(self):
        shutil.copyfile(self.kit / "archive/B/manifest.sig", self.kit / "archive/A/manifest.sig")
        self.assertEqual(self.cli("check").returncode, 2)

    def test_hosted_comparison(self):
        hosted, depth = run.audit(self.kit, PIN, self.w, self.store, HOSTED)
        self.assertEqual(depth, 1)
        self.assertEqual(hosted["metadata"]["operator"], "github-ci")
        self.assertEqual(hosted["outcome"], "MATCH")
        for key in ("comparison", "native", "answers"):
            self.assertEqual(hosted[key], self.head[key])

    def test_workstation_submission(self):
        folder = RELEASE / "R3"
        sums = (folder / "SHA256SUMS").read_bytes()
        self.assertEqual(run.digest(sums),
                         "383d1b91f7f2f8be30f4ca78e80ac577c1f5169e106411adb82a8749d9fbf3ad")
        for line in sums.decode("ascii").splitlines():
            expected, path = line.split("  ")
            self.assertEqual(run.digest(run.read(ROOT / path)), expected, path)
        result = self.cli("audit", self.store, WORKSTATION)
        self.assertEqual(result.returncode, 0)
        for name in ("audit.json", "result.json"):
            self.assertEqual(result.stdout, (folder / name).read_bytes())
        self.assertEqual((folder / "status.txt").read_text(), "replay=0 audit=0\n")

    def test_workstation_matches_original_and_both_replays(self):
        workstation, depth = run.audit(self.kit, PIN, self.w, self.store, WORKSTATION)
        self.assertEqual(depth, 1)
        self.assertEqual(workstation["metadata"]["operator"], "EmergentMonk")
        self.assertEqual(workstation["outcome"], "MATCH")
        self.assertEqual(self.w.encode(workstation["comparison"]),
                         (ROOT / "evidence/PQCR-001A/archive/report.json").read_bytes())
        for identity in (HEAD, HOSTED):
            prior, _ = run.audit(self.kit, PIN, self.w, self.store, identity)
            for key in ("comparison", "native", "answers"):
                self.assertEqual(workstation[key], prior[key], (identity, key))

    def test_retained_correction_and_missing_parent(self):
        result = self.cli("audit", self.store, HEAD)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["chain_length"], 2)
        self.assertEqual(self.head["report_sha256"], run.REPORT)
        self.assertEqual(len(self.head["answers"]), 16)
        parent = self.head["metadata"]["corrects"]
        self.assertEqual(self.cli("audit", self.store, parent).returncode, 1)
        (self.store / (parent + ".json")).unlink()
        self.assertEqual(self.cli("audit", self.store, HEAD).returncode, 2)

    def test_unsupported_retained_and_never_overwritten(self):
        proc = self.cli("run", "out", "--operator", "test")
        self.assertEqual(proc.returncode, 1)
        result = json.loads(proc.stdout)
        self.assertEqual(result["summary"]["unsupported"], 20)
        path = self.work / "out" / (result["record_sha256"] + ".json")
        data = path.read_bytes()
        with self.assertRaises(FileExistsError):
            run.publish(path.parent, json.loads(data))
        self.assertEqual(path.read_bytes(), data)

    def test_invalid_correction_cannot_publish(self):
        for args in (("--correct", HEAD), ("--reason", "SETUP"),
                     ("--correct", "../elsewhere", "--reason", "SETUP")):
            proc = self.cli("run", "out", "--operator", "test", *args)
            self.assertEqual(proc.returncode, 2)
        self.assertFalse((self.work / "out").exists())
        self.assertEqual(self.cli("run", self.kit / "out", "--operator", "test").returncode, 2)

    def test_rehashed_inconsistent_claims(self):
        for key, value in (("outcome", "UNSUPPORTED"), ("report_sha256", "0" * 64),
                           ("answers", {}), ("differing_rows", ["extra"]), ("comparison", {})):
            forged = dict(self.head, **{key: value})
            identity = run.publish(self.store, forged)
            self.assertEqual(self.cli("audit", self.store, identity).returncode, 2)

    def recompute(self, case, value):
        answers = copy.copy(self.head["answers"])
        answers[case] = value
        return run.compare(self.kit, self.w, self.head["native"], answers)

    def test_wrong_first_failure_and_error_are_distinct(self):
        case = "PQCR-001.AB.changed-manifest"
        result = self.recompute(case, "ACCEPT")
        self.assertEqual(result["differing_rows"], [case])
        row = result["comparison"]["rows"][7]
        self.assertEqual(row["observed"]["first_failure"], "PAYLOAD_DIGEST")
        self.assertEqual(row["classification"], "mismatched")
        failure = self.recompute(case, "EXECUTION_ERROR")["comparison"]["summary"]
        self.assertEqual((failure["matched"], failure["execution_error"]), (19, 1))

    def test_native_drift_even_with_exact_report(self):
        changed = dict(self.head["native"], A="0" * 64)
        result = run.compare(self.kit, self.w, changed, self.head["answers"])
        self.assertEqual(result["report_sha256"], run.REPORT)
        self.assertEqual(result["outcome"], "NATIVE_BUILD_DIFFERS")

    def test_failed_control_retains_attempt_without_rows_running(self):
        answers = {}
        result = run.compare(self.kit, self.w, self.head["native"], answers,
                             {"A": lambda *_: True, "B": lambda *_: None})
        self.assertEqual(result["outcome"], "CONTROL_FAILURE")
        self.assertEqual(result["comparison"]["summary"]["unexecuted"], 20)
        self.assertEqual(len(answers), 4)
        self.assertIn("EXECUTION_ERROR", answers.values())
