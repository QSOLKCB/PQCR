"""PQCR-203. No provider installs needed for the regression suite."""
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
from agility import protocol as p, study, worker

PIN = "d176f5ddc9ed70352b559454618dbb70cc9d29058f2220e0415e23a2996314a5"
MISSING = ROOT / "evidence/PQCR-203-unavailable"
MISSING_PIN = "114e9b1195c087ee0d22a7fbc155b88e19468095a4451bd44e2f6dd3a08452f4"


def read(name):
    return json.loads((study.RETAINED / (name + ".json")).read_bytes())


def inputs():
    doc = read("baseline")
    return dict(**doc["cbom"]["observed"], controls=doc["controls"],
                archive=[[r["observed"], r["witness"]] for r in doc["rows"][:52]],
                kem=[r["observed"] for r in doc["rows"][52:]],
                timings={t["profile"]: dict(status=t["status"], ns=t["ns"]) for t in doc["timings"]})


class AgilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = p.corpus()

    def derive(self, raw):
        return p.phase_record("1" * 32, "baseline", raw, self.corpus)

    def test_complete_matrix(self):
        result = study.audit(study.RETAINED, PIN)
        self.assertEqual(result["status"], "MATCH")
        self.assertEqual(result["rollback"], "RESTORED")
        for phase in p.PHASES:
            record = read(phase)
            self.assertEqual(record["summary"][p.MATCH], 76)
            self.assertEqual(len({r["id"] for r in record["rows"]}), 76)
            self.assertEqual(Counter(r["profile"] for r in record["rows"]),
                             {"archive-v1": 20, "archive-v2": 32, p.KEM: 24})
            self.assertEqual(result["phases"][phase]["samples"], 60)
            self.assertEqual(record["controls"], {"A": ["ACCEPT", "REJECT"], "B": ["ACCEPT", "REJECT"]})
        for change in ("baseline_to_update", "update_to_rollback"):
            delta = result[change]
            self.assertEqual(delta["changed_wheels"], ["cryptography"])
            self.assertEqual(delta["changed_cases"], [])
            for pair in delta["providers"].values():
                self.assertEqual(set(pair["A"]), {"version", "backend", "native_sha256"})
                self.assertEqual(pair["B"], {})

    def test_unavailable_rollback_retains_observations_and_failure_exit(self):
        result = study.audit(MISSING, MISSING_PIN)
        self.assertEqual(result["rollback"], "UNAVAILABLE")
        for phase in ("baseline", "update"):
            self.assertEqual(result["phases"][phase]["summary"][p.MATCH], 76)
        self.assertEqual(result["phases"]["rollback"]["summary"][p.UNKNOWN], 76)
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", study.__file__, "verify",
                               MISSING, "--sha256", MISSING_PIN], capture_output=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout)["rollback"], "UNAVAILABLE")

    def test_replay_after_failed_update_and_exclusive_publication(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "records"
            def invoke(python, phase, run, corpus):
                raw = {"error": "TIMEOUT"} if phase == "update" else inputs()
                return p.phase_record(run, phase, raw, corpus)
            with patch.object(study, "invoke", side_effect=invoke) as run:
                result = study.study(out, "old", "new", "old")
                self.assertEqual([c.args[0] for c in run.call_args_list], ["old", "new", "old"])
                self.assertEqual(result["status"], "INCOMPLETE_OR_DIFFERENT")
                self.assertEqual(result["rollback"], "BASELINE_REPLAYED")
                self.assertEqual(result["phases"]["update"]["summary"][p.FAILED], 76)
                with self.assertRaises(FileExistsError):
                    study.study(out, "new", "new", "new")

    def test_wrong_stage_witness_and_provider_error(self):
        raw = inputs()
        raw["archive"][1][0] = "SIGNATURE"
        raw["archive"][2][1] = "KEY_TRUST"
        raw["archive"][3][0] = "PROVIDER_ERROR"
        with self.assertRaises(ValueError):
            self.derive(raw)
        raw["timings"][p.profiles.V1] = None
        doc = self.derive(raw)
        self.assertEqual(doc["summary"][p.DIFFERENT], 2)
        self.assertEqual(doc["summary"][p.FAILED], 1)
        self.assertEqual([t["profile"] for t in doc["timings"]], [p.profiles.V2])

    def test_control_failure_blocks_dispatch_and_timing(self):
        raw = inputs()
        raw["controls"]["B"] = ["ACCEPT", "ACCEPT"]
        with self.assertRaises(ValueError):
            self.derive(raw)
        for pair, row in zip(raw["archive"], read("baseline")["rows"]):
            if row["verifier"] == "B":
                pair[:] = [p.SKIP, p.SKIP]
        raw["timings"] = dict.fromkeys(p.NAMES)
        self.assertEqual(self.derive(raw)["summary"][p.UNKNOWN], 26)
        with patch.object(worker, "control", return_value="REJECT"), patch.object(worker, "measure") as time:
            worker.signatures(self.corpus[0], raw["providers"][p.DSA])
            time.assert_not_called()

    def test_kem_directions_guards_and_disagreement(self):
        raw = inputs()
        raw["kem"][12] = "DISAGREED"
        raw["kem"][19] = "AGREED"
        raw["kem"][3] = "PROVIDER_ERROR"
        doc = self.derive(raw)
        self.assertEqual(doc["summary"][p.DIFFERENT], 2)
        self.assertEqual(doc["summary"][p.FAILED], 1)
        raw["kem"][3] = "DISAGREED"
        with self.assertRaises(ValueError):
            self.derive(raw)
        raw = inputs()
        raw["providers"][p.KEM]["A"] = "UNSUPPORTED"
        for i, row in enumerate(self.corpus[1]):
            if "A" in (row["key_generator"], row["encapsulator"]):
                raw["kem"][i] = "UNSUPPORTED"
        self.assertEqual(self.derive(raw)["summary"][p.UNSUPPORTED], 18)

    def test_incomplete_or_malformed_samples(self):
        for ns in ([1] * 29, [0] * 30, [-1] * 30, [True] * 30, [1.5] * 30):
            raw = inputs()
            raw["timings"][p.profiles.V1]["ns"] = ns
            with self.assertRaises(ValueError):
                self.derive(raw)
        with patch.object(worker, "decision", side_effect=["ACCEPT"] * 5 + ["SIGNATURE"]):
            sample = worker.measure({"public.key": b"x"}, None)
        self.assertEqual((sample["status"], len(sample["ns"])), ("DIFFERENT", 2))

    def test_rehashed_false_claims(self):
        for change in ("stage", "duplicate", "count", "profile", "native", "secret", "metadata"):
            with self.subTest(change=change), TemporaryDirectory() as tmp:
                root = Path(tmp) / "copy"
                shutil.copytree(study.RETAINED, root)
                record, manifest = read("update"), read("matrix")
                if change == "stage":
                    record["rows"][1]["observed"] = "SIGNATURE"
                elif change == "duplicate":
                    record["rows"][2] = record["rows"][1]
                elif change == "count":
                    record["summary"][p.MATCH] = 75
                elif change == "profile":
                    record["cbom"]["declared"]["kem_profile_sha256"] = "0" * 64
                elif change == "native":
                    record["cbom"]["observed"]["providers"][p.KEM]["B"]["native_sha256"] = "0" * 64
                elif change == "metadata":
                    record["cbom"]["observed"]["environment"]["metadata_sha256"]["A"] = None
                else:
                    record["rows"][-1]["secret"] = "SENTINEL"
                manifest["phases"]["update"]["sha256"] = p.cbom.sha(record)
                for name, obj in (("matrix", manifest), ("update", record)):
                    (root / (name + ".json")).write_bytes(p.canonical(obj))
                with self.assertRaises(ValueError):
                    study.audit(root, p.cbom.sha(manifest))

    def test_inventory_pin_and_cross_run_substitution(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "copy"
            shutil.copytree(study.RETAINED, root)
            with self.assertRaises(ValueError):
                study.audit(root, "0" * 64)
            extra = root / "extra"
            extra.touch()
            with self.assertRaises(ValueError):
                study.audit(root, PIN)
            extra.unlink()
            file = root / "baseline.json"
            file.unlink()
            file.symlink_to(study.RETAINED / file.name)
            with self.assertRaises(ValueError):
                study.audit(root, PIN)
            file.unlink()
            shutil.copyfile(MISSING / file.name, file)
            manifest = read("matrix")
            manifest["phases"]["baseline"] = json.loads((MISSING / "matrix.json").read_bytes())["phases"]["baseline"]
            (root / "matrix.json").write_bytes(p.canonical(manifest))
            with self.assertRaises(ValueError):
                study.audit(root, p.cbom.sha(manifest))

    def test_kem_excludes_material_and_diagnostics(self):
        with patch.object(worker, "identify", return_value={}), patch.object(worker, "adapter", return_value=(1, 2)), \
                patch.object(worker.kem, "exchange", return_value=("AGREED", (b"SENTINEL",))):
            self.assertEqual(worker.exchange("baseline", "A", "B", "original"), "AGREED")
        for value in (b"AGREED SENTINEL", b"REJECT", b"AGREED\n", b"\xff"):
            with patch.object(worker.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, value)):
                self.assertEqual(worker.isolated_exchange("baseline", self.corpus[1][0]), "MALFORMED_OUTPUT")
        with patch.object(study.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b'SENTINEL')):
            record = study.invoke("python", "baseline", "1" * 32, self.corpus)
            self.assertEqual(record["summary"][p.FAILED], 76)
            self.assertNotIn(b"SENTINEL", p.canonical(record))
