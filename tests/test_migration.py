"""Offline PQCR-004 tests. The live provider switch runs separately on Linux."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from migration import study as m

RETAINED = ROOT / "evidence/PQCR-004"
DIGEST = "d5f98360a0cd8392824a2af6fea5ceb53c1c2bda993cce0d9e70ae511812327c"


class MigrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "new"
        self.corpus = m.load()
        self.saved = json.loads((RETAINED / "report.json").read_bytes())
        self.readings = [p["evidence"] for p in self.saved["phases"]]
        self.replay = self.saved["original_replay_sha256"]

    def test_frozen_schedule(self):
        data, _ = m.verify(RETAINED, DIGEST)
        self.assertEqual(data["summary"][m.MATCH], 50)
        self.assertEqual(data["rollback"], "RESTORED")
        self.assertEqual(data["original_replay_sha256"], self.corpus[0]["report_sha256"])
        self.assertEqual([(p["phase"], p["verifier"]) for p in data["phases"]],
                         [("baseline", "A"), ("baseline", "B"), ("replacement", "C"),
                          ("rollback", "A"), ("rollback", "B")])
        for phase in data["phases"]:
            self.assertEqual(len(phase["evidence"]["signatures"]), 6)
            self.assertEqual(len({r["id"] for r in phase["rows"]}), 10)
            self.assertEqual(phase["evidence"]["controls"], ["ACCEPT", "REJECT"])

    def test_pin_and_signature_drift_before_provider_execution(self):
        root = self.folder
        for path in ("src/pqcr", "cost", "migration", "scripts", "tests/vectors", m.HISTORY):
            shutil.copytree(ROOT / path, root / path)
        shutil.copy(ROOT / "uv.lock", root)
        self.assertEqual(m.load(root), self.corpus)
        for path in ("migration/corpus.json", "uv.lock", m.HISTORY + "/pins.json",
                     m.HISTORY + "/archive/B/manifest.sig", m.HISTORY + "/archive/report.json"):
            with self.subTest(path=path):
                original = (root / path).read_bytes()
                (root / path).write_bytes(bytes([original[0] ^ 1]) + original[1:])
                with self.assertRaises(m.CheckError):
                    m.load(root)
                (root / path).write_bytes(original)

    def test_rejection_at_wrong_stage_is_different(self):
        self.readings[2]["signatures"]["A.changed-payload"] = "REJECT"
        self.readings[2]["signatures"]["B.original"] = "REJECT"
        data = m.report(self.corpus, self.readings, self.replay)
        self.assertEqual(data["summary"][m.DIFFERENT], 2)
        rows = data["phases"][2]["rows"]
        self.assertEqual(rows[1]["reason"], "STAGE_MISMATCH")
        self.assertEqual(rows[5]["reason"], "DECISION_MISMATCH")

    def test_negative_case_cannot_absorb_provider_failure(self):
        for verdict, outcome in (("UNSUPPORTED", m.UNSUPPORTED), ("TIMEOUT", m.FAILED),
                                 ("MALFORMED_OUTPUT", m.FAILED), ("PROVIDER_ERROR", m.FAILED)):
            self.readings[2]["signatures"]["A.changed-manifest"] = verdict
            data = m.report(self.corpus, self.readings, self.replay)
            self.assertEqual(data["summary"][outcome], 1)
            self.assertIsNone(data["phases"][2]["rows"][2]["observed"])

    def test_vector_mismatch_prevents_compatibility_claim(self):
        self.readings[2]["controls"][1] = "ACCEPT"
        data = m.report(self.corpus, self.readings, self.replay)
        self.assertEqual(data["summary"][m.DIFFERENT], 10)
        self.assertEqual(data["phases"][2]["rows"][0]["reason"], "VECTOR_MISMATCH")

    def test_unsupported_format_stops_dispatch(self):
        registry = self.corpus[0]
        registry["supported_formats"]["C"] = []
        with patch.object(m.subprocess, "run") as launch:
            self.assertEqual(m.collect("C", registry), {"error": "UNSUPPORTED_FORMAT"})
            launch.assert_not_called()

    def test_bad_worker_status_and_redaction(self):
        for result, error in ((subprocess.CompletedProcess([], 1, b"PRIVATE"), "WORKER_FAILED"),
                              (subprocess.CompletedProcess([], 0, b"PRIVATE"), "MALFORMED_OUTPUT")):
            with patch.object(m.subprocess, "run", return_value=result):
                self.assertEqual(m.collect("C", self.corpus[0]), {"error": error})
        with patch.object(m.subprocess, "run", side_effect=subprocess.TimeoutExpired([], 1)):
            self.assertEqual(m.collect("C", self.corpus[0]), {"error": "TIMEOUT"})

    def test_rollback_runs_after_candidate_failure_and_cli_fails(self):
        self.readings[2] = {"error": "WORKER_FAILED"}
        with patch.object(m, "collect", side_effect=self.readings) as read, \
                patch.object(m, "replay_original", return_value=self.replay) as replay:
            data, digest = m.run(self.folder)
        self.assertEqual([args[0][0] for args in read.call_args_list], list("ABCAB"))
        replay.assert_called_once()
        self.assertEqual(data["summary"][m.FAILED], 10)
        self.assertEqual(data["rollback"], "RESTORED")
        self.assertEqual(m.verify(self.folder, digest)[0], data)
        call = subprocess.run([sys.executable, "-I", "-B", m.__file__, "verify", str(self.folder),
                               "--sha256", digest], capture_output=True)
        self.assertEqual(call.returncode, 1)
        self.assertEqual(json.loads(call.stdout)["summary"][m.FAILED], 10)
        with self.assertRaises(FileExistsError):
            m.run(self.folder)

    def test_rollback_requires_replay_and_both_providers(self):
        data = m.report(self.corpus, self.readings, None)
        self.assertEqual(data["rollback"], "UNCONFIRMED")
        self.readings[4] = {"error": "UNSUPPORTED"}
        data = m.report(self.corpus, self.readings, self.replay)
        self.assertEqual(data["rollback"], "UNCONFIRMED")
        self.assertEqual(data["summary"][m.UNSUPPORTED], 10)

    def test_rehashed_false_claims(self):
        self.folder.mkdir()
        for change in (
                lambda r: r["summary"].update(EXECUTION_FAILED=5),
                lambda r: r["phases"].pop(),
                lambda r: r["phases"].reverse(),
                lambda r: r["phases"][0]["rows"].pop(),
                lambda r: r["phases"][2]["rows"][0].update(reason="forged"),
                lambda r: r["phases"][3]["evidence"]["provider"].update(native_sha256="0" * 64),
                lambda r: r["phases"][2]["evidence"]["signatures"].pop("A.original"),
                lambda r: r["phases"][2]["evidence"]["controls"].append("ACCEPT"),
                lambda r: r.update(original_replay_sha256=None),
                lambda r: r.update(corpus_sha256="0" * 64)):
            data = deepcopy(self.saved)
            change(data)
            raw = m.canonical(data)
            (self.folder / "report.json").write_bytes(raw)
            with self.assertRaises(m.CheckError):
                m.verify(self.folder, m.archive.digest(raw))

    def test_closed_inventory_and_trusted_digest(self):
        shutil.copytree(RETAINED, self.folder)
        with self.assertRaises(m.CheckError):
            m.verify(self.folder, "0" * 64)
        (self.folder / "extra").touch()
        with self.assertRaises(m.CheckError):
            m.verify(self.folder, DIGEST)
