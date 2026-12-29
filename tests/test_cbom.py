"""Provider-free controls for PQCR-201 records and their source bindings."""
import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pqcr import cbom as c, profiles
from pqcr.excavation import CheckError
from pqcr.receipt import canonical, parse

DATA = ROOT / "evidence/PQCR-201"


def raw(name):
    return (DATA / (name + ".json")).read_bytes()


def reseal(obj):
    receipt = obj["receipt"]
    receipt.update(cbom_sha256=c.sha(obj["cbom"]), observation_sha256=c.sha(obj["observation"]))
    del receipt["receipt_identity"]
    receipt["receipt_identity"] = c.digest(b"PQCR/run-receipt/v1\x00" + canonical(receipt))
    return canonical(obj)


class BillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = profiles.registry(ROOT / "profiles")

    def test_original_probes_bound_without_backfilling(self):
        with patch("pqcr.archive.Provider.call", side_effect=AssertionError):
            for name, pin in c.HISTORY.items():
                run = c.retained(self.records, name)
                self.assertEqual(canonical(run), raw(name))
                self.assertEqual(run["receipt"]["observation_sha256"], pin)
                self.assertEqual(run["receipt"]["cbom_sha256"], c.sha(run["cbom"]))
                self.assertIsNone(run["cbom"]["observed"]["environment"])
                self.assertIn("runtime_environment", run["cbom"]["unresolved"])
                self.assertEqual(run["cbom"]["declared"]["source"]["commit"], c.PRIOR)

    def test_live_coverage_and_prior_comparison(self):
        for name, prior in [("live-v1", "import-probe"), ("live-v2", "admission"),
                            ("live-partial", "partial")]:
            run = c.verify(raw(name), self.records)
            bill = run["cbom"]
            self.assertEqual(bill["run_id"], run["receipt"]["run_id"])
            self.assertEqual(run["receipt"]["observation_sha256"], c.HISTORY[prior])
            self.assertEqual(bill["observed"]["providers"], run["observation"]["providers"])
            nodes = bill["derived"]["graph"]["nodes"]
            self.assertEqual(set(nodes), {"A", "B"})
            if name == "live-partial":
                self.assertIn("B.implementation", bill["unresolved"])
                self.assertIsNone(nodes["B"]["native_sha256"])
                self.assertEqual(bill["derived"]["graph"]["edges"][0]["relation"], "UNRESOLVED")
                self.assertEqual(run["summary"]["unsupported"], 16)
            else:
                self.assertEqual(run["status"], "MATCH")
                self.assertEqual(bill["derived"]["graph"]["edges"][0]["relation"],
                                 "DISTINCT_REPORTED_FAMILIES")

    def test_declared_lock_is_not_observed_installation(self):
        bill = parse(raw("live-v2"))["cbom"]
        deps = bill["declared"]["dependencies"]
        self.assertEqual(deps["lock_sha256"], c.digest((ROOT / "uv.lock").read_bytes()))
        self.assertEqual(set(deps["packages"]), {"cryptography", "pqcrypto", "cffi", "pycparser"})
        self.assertIsNone(deps["packages"]["pqcrypto"]["sdist_sha256"])
        self.assertIn("installed_wheel_identity", bill["unresolved"])
        for package in deps["packages"].values():
            self.assertIn(package["reference_sha256"], (ROOT / "uv.lock").read_text())

    def test_shared_implementation_fixture(self):
        fixture = c.synthetic()
        self.assertEqual(canonical(fixture), raw("shared-openssl"))
        self.assertEqual(fixture["observed"], {})
        graph = fixture["derived"]["graph"]
        relationships = {(e["left"], e["right"]): e["relation"] for e in graph["edges"]}
        self.assertEqual(relationships[("binding", "cli")], "SAME_NATIVE_BYTES")
        self.assertEqual(relationships[("binding", "other-build")], "SHARED_FAMILY")
        self.assertEqual(len(relationships), 3)

    def test_rehashed_claims_and_cross_run_substitution(self):
        for path, value in [
            ("cbom.schema", "pqcr.cbom.v2"), ("cbom.extra", 1), ("cbom.run_id", "0" * 32),
            ("cbom.declared.profile_identity", "0" * 64),
            ("cbom.declared.dependencies.packages.cffi.version", "0.0"),
            ("cbom.declared.source.inventory_sha256", "1" * 64),
            ("cbom.derived.graph.edges", []), ("cbom.unresolved", []),
            ("cbom.observed.environment.hostname", "SENTINEL"),
            ("cbom.observed.providers", parse(raw("live-partial"))["observation"]["providers"]),
            ("observation.providers.A.status", "UNSUPPORTED"), ("observation.providers.B.controls", []),
            ("observation.providers.A.observed.backend", "OpenSSL SENTINEL PRIVATE"),
            ("observation.summary.matched", 31), ("observation.rows", []),
            ("observation.profile_id", "archive-v1"), ("status", "INVALID"),
            ("receipt.profile_identity", "0" * 64), ("receipt.run_id", "0" * 32),
        ]:
            with self.subTest(path=path):
                obj = parse(raw("live-v2"))
                keys = path.split(".")
                target = obj
                for k in keys[:-1]:
                    target = target[k]
                target[keys[-1]] = value
                with self.assertRaises(CheckError):
                    c.verify(reseal(obj), self.records)

    def test_wrong_first_failure_even_with_changed_classification(self):
        obj = parse(raw("live-v2"))
        row = next(r for r in obj["observation"]["rows"] if r["id"].endswith("extra-member"))
        row.update(first_failure="PAYLOAD_DIGEST", classification="mismatched")
        for section in [obj, obj["observation"]]:
            section["summary"].update(matched=31, mismatched=1)
            section["status"] = "INCOMPLETE_OR_DIFFERENT"
        obj["receipt"]["status"] = obj["status"]
        with self.assertRaises(CheckError):
            c.verify(reseal(obj), self.records)

    def test_strict_canonical_boundaries(self):
        data = raw("live-v2")
        for bad in (data + b"\n", b"[]", b"{" + b'"cbom":null,' + data[1:],
                    data[:-1], b"\xff", b" " * 65537, b'{"profile_id":[]}'):
            with self.assertRaises(CheckError):
                c.verify(bad, self.records)

    def test_control_and_execution_failures_preserved(self):
        for status, field in [("EXECUTION_ERROR", "execution_error"), ("CONTROL_FAILURE", "unexecuted"),
                              ("UNSUPPORTED", "unsupported")]:
            def failed(provider, vectors):
                if status == "CONTROL_FAILURE":
                    entry = copy.deepcopy(parse(raw("live-v2"))["observation"]["providers"][provider.label])
                    entry["controls"][0]["observed"] = "REJECT"
                    entry["status"] = status
                    return entry
                return dict(status=status, controls=[])
            with patch.object(c.probe, "capability", failed):
                run = c.live(self.records["archive-v2"])
            self.assertEqual(run["summary"][field], 32)
            self.assertEqual(c.verify(canonical(run), self.records), run)
            self.assertNotEqual(run["status"], "MATCH")

    def test_live_ids_precede_probe_and_no_circular_reference(self):
        def simulate(*args):
            self.assertTrue(identifier.called)
            return parse(raw("live-v1"))["observation"]
        with patch.object(c, "uuid4", wraps=c.uuid4) as identifier, patch.object(c.probe, "run", simulate):
            a, b = (c.live(self.records["archive-v1"]) for _ in range(2))
        self.assertNotEqual(a["receipt"]["receipt_identity"], b["receipt"]["receipt_identity"])
        self.assertNotIn(b"receipt_identity", canonical(a["cbom"]))

    def test_cli_offline_exit_and_redaction(self):
        with TemporaryDirectory() as work:
            def invoke(*args):
                return subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "scripts/cbom.py", *args],
                                      cwd=work, capture_output=True)
            checked = invoke("check")
            self.assertEqual(checked.returncode, 0)
            self.assertEqual(json.loads(checked.stdout)["verified"], 6)
            path = Path(work) / "copy.json"
            for name, code in [("live-v1", 0), ("live-v2", 0), ("live-partial", 1)]:
                path.write_bytes(raw(name))
                pin = c.digest(raw(name))
                self.assertEqual(invoke("verify", path, "--sha256", pin).returncode, code)
                self.assertEqual(invoke("verify", path, "--sha256", "0" * 64).returncode, 2)
            path.unlink()
            path.symlink_to(DATA / "live-partial.json")
            self.assertEqual(invoke("verify", path, "--sha256", pin).returncode, 2)
            path.unlink()
            path.write_bytes(b"SENTINEL")
            result = invoke("verify", path, "--sha256", c.digest(path.read_bytes()))
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertNotIn(b"SENTINEL", result.stderr)
