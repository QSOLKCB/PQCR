"""Synthetic operator fixtures exercise the R2 reader without claiming a new replay."""
import json
import shutil
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from terrain import r2

REV = "a" * 40
ENV = dict(GITHUB_ACTOR="tester", GITHUB_TRIGGERING_ACTOR="tester", GITHUB_EVENT_NAME=r2.MANUAL,
           GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=r2.REPO,
           GITHUB_WORKFLOW_REF=f"{r2.REPO}/.github/workflows/terrain-r2.yml@refs/heads/main",
           GITHUB_SHA=REV, GITHUB_RUN_ID="123", GITHUB_RUN_ATTEMPT="1",
           PACKAGE_SHA256=r2.study.PIN, CONFIRMED="true")


class HostedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.context = r2.setup(Path(tmp.name) / "review")
        cls.target = json.loads((ROOT / "evidence/PQCR-204/arm64.json").read_bytes())

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / "r2"
        self.folder = self.work / "public"
        self.folder.mkdir(parents=True)

    def fixture(self, *, actor="tester", error=None, host=None, manual=True):
        terrain, package, reference, registry, protocol = self.context
        if manual:
            req = r2.request(actor, actor, r2.MANUAL, ENV["GITHUB_REF"], ENV["GITHUB_WORKFLOW_REF"],
                             REV, "123", "1", terrain.PIN, "true")
        else:
            req = r2.request(actor, actor, "pull_request", "refs/pull/3/merge",
                             f"{r2.REPO}/.github/workflows/terrain.yml@refs/pull/3/merge",
                             REV, "123", "1", terrain.PIN, "false")
        for i, name in enumerate(r2.RECORDS):
            reason = error if i else "NOT_PREPARED"
            attempts = ({p: dict(error=reason) for p in terrain.PROFILES}
                        if reason else self.target["attempts"])
            record = terrain.record(str(i) * 32, req["actor"], req["kind"],
                                    host or self.target["receipt"]["host"], package, protocol,
                                    registry, reference, attempts)
            (self.folder / name).write_bytes(terrain.encode(record))
        prep = "failure" if error == "INTERPRETER_UNAVAILABLE" else "success"
        self.meta = dict(request=req, preparation=prep, exits=[1, int(bool(error))])
        self.seal()

    def seal(self):
        (self.folder / "provenance.json").write_bytes(r2.study.encode(self.meta))
        index = r2.inventory(self.folder)
        (self.folder / "SHA256SUMS").write_bytes(index)
        self.pin = r2.digest(index)

    def cli(self, pin=None):
        return subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "terrain/r2.py",
                               "verify", self.folder, "--sha256", pin or self.pin, "--revision", REV],
                              cwd=self.work, capture_output=True)

    def test_frozen_handoff_rechecked_before_dispatch(self):
        work = self.work / "stage"
        r2.stage(work, ENV)
        path = work / "incoming/terrain/live.py"
        path.write_bytes(path.read_bytes() + b" ")
        with patch.object(subprocess, "run") as run, self.assertRaises(ValueError):
            r2.collect(work, "success")
        run.assert_not_called()
        self.assertFalse((work / "public").exists())

    def test_inputs_rejected_before_staging(self):
        for key, value in (("CONFIRMED", "false"), ("GITHUB_TRIGGERING_ACTOR", "another"),
                           ("GITHUB_REF", "refs/heads/other"), ("GITHUB_EVENT_NAME", "push"),
                           ("PACKAGE_SHA256", "0" * 64), ("GITHUB_WORKFLOW_REF", "other"),
                           ("GITHUB_RUN_ATTEMPT", "0"), ("GITHUB_SHA", "short")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                r2.stage(self.work / "stage", {**ENV, key: value})
        self.assertFalse((self.work / "stage").exists())

    def test_manual_match_still_needs_external_review(self):
        self.fixture()
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = json.loads(result.stdout)
        self.assertEqual(doc["live"]["independence"], "UNVERIFIED")
        self.assertEqual(doc["live"]["live"][r2.study.MATCH], 76)
        self.assertEqual(doc["blocked"]["live"][r2.study.UNKNOWN], 76)
        self.assertEqual(doc["request"]["actor"], "tester")

    def test_automation_is_never_a_manual_return(self):
        self.fixture(manual=False)
        report = r2.verify(self.folder, self.pin, REV, manual=False)
        self.assertEqual(report["request"]["kind"], "AUTOMATION")
        self.assertEqual(self.cli().returncode, 2)

    def test_incomplete_and_failed_preparation_preserve_exit(self):
        for error in ("INTERPRETER_UNAVAILABLE", "WORKER_FAILED"):
            self.fixture(error=error)
            result = self.cli()
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(result.stdout)["live"]["status"], "INCOMPLETE_OR_DIFFERENT")
            self.meta["exits"] = [1, 0]
            self.seal()
            with self.assertRaises(ValueError):
                r2.verify(self.folder, self.pin, REV)

    def test_wrong_host_actor_and_revision(self):
        self.fixture(error="WORKER_FAILED", host=dict(r2.study.TARGET, python="3.12.3", machine="x86_64"))
        with self.assertRaises(ValueError):
            r2.verify(self.folder, self.pin, REV)
        self.fixture()
        with self.assertRaises(ValueError):
            r2.verify(self.folder, self.pin, "b" * 40)
        self.meta["request"].update(actor="other", trigger="other")
        self.seal()
        with self.assertRaises(ValueError):
            r2.verify(self.folder, self.pin, REV)

    def test_resealed_records_and_redaction(self):
        self.fixture()
        self.assertEqual(self.cli("0" * 64).returncode, 2)
        record = self.folder / "return.json"
        record.write_bytes(record.read_bytes().replace(b'"MATCH"', b'"DIFFERENT"'))
        self.seal()
        with self.assertRaises(ValueError):
            r2.verify(self.folder, self.pin, REV)
        self.fixture()
        (self.folder / "private-material").touch()
        bad = self.cli()
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn(b"private-material", bad.stderr)
        (self.folder / "private-material").unlink()
        record.rename(self.work / "copy")
        record.symlink_to(self.work / "copy")
        with self.assertRaises(ValueError):
            r2.verify(self.folder, self.pin, REV)


class RetainedReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = shutil.copytree(r2.RETAINED, Path(tmp.name) / "return")
        self.local = self.root / "local"

    def test_provider_free_check_from_another_directory(self):
        result = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "terrain/r2.py", "check"],
                                cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        audit = json.loads(result.stdout)
        self.assertEqual(audit["providers"], "NOT_RUN")
        self.assertEqual(audit["independence"], "UNVERIFIED")
        self.assertEqual(audit["operator"], "EmergentMonk")
        self.assertEqual(audit["blocked_unresolved"], 76)
        self.assertEqual(audit["live"][r2.study.MATCH], 76)
        self.assertEqual(audit["verification_bytes"], 2634)
        self.assertEqual(audit["verification_sha256"], r2.digest((self.local / "verification.json").read_bytes()))

    def test_both_inventories_and_links(self):
        for folder in (self.root, self.local, self.root / "hosted"):
            extra = folder / "unexpected"
            extra.touch()
            with self.assertRaises(ValueError):
                r2.check(self.root)
            extra.unlink()
        status = self.local / "status.txt"
        copy = self.root.parent / "copy"
        status.rename(copy)
        status.symlink_to(copy)
        with self.assertRaises(ValueError):
            r2.check(self.root)

    def test_changed_environment_and_resealed_report(self):
        (self.local / "environment.txt").write_bytes(b"altered")
        with self.assertRaises(ValueError):
            r2.check(self.root)
        shutil.copyfile(r2.RETAINED / "local/environment.txt", self.local / "environment.txt")
        path = self.local / "verification.json"
        path.write_bytes(path.read_bytes().replace(b"UNVERIFIED", b"VERIFIED"))
        index = b"".join(f"{r2.digest((self.local / n).read_bytes())}  {n}\n".encode()
                         for n in r2.LOCAL_FILES)
        (self.local / "SHA256SUMS").write_bytes(index)
        with self.assertRaises(ValueError):
            r2.check(self.root)
        # Even changing the local trust anchor cannot replace the hosted comparison.
        with patch.object(r2, "LOCAL_INDEX", r2.digest(index)), self.assertRaises(ValueError):
            r2.check(self.root)

    def test_changed_hosted_control_and_failed_workstation_exit(self):
        control = self.root / "hosted/blocked.json"
        control.write_bytes((control.parent / "return.json").read_bytes())
        with self.assertRaises(ValueError):
            r2.check(self.root)
        shutil.copyfile(r2.RETAINED / "hosted/blocked.json", control)
        (self.local / "status.txt").write_bytes(b"verification_exit=1\n")
        with self.assertRaises(ValueError):
            r2.check(self.root)
