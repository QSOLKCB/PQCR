"""PQCR-200 admission, fixture and capability controls. No provider installation required."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pqcr import profiles as p, probe
from pqcr.excavation import CheckError
from pqcr.receipt import canonical

STORE = ROOT / "profiles"
PUBLIC = ROOT / "evidence/PQCR-200"


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.directory = shutil.copytree(STORE, self.work / "profiles")
        self.path = self.directory / "archive-v2.json"
        self.raw = self.path.read_bytes()

    def cli(self, *args):
        return subprocess.run([sys.executable, "-I", "-S", "-B", ROOT / "scripts/profiles.py",
                               *args], cwd=self.work, capture_output=True)

    def test_import_candidate_and_independent_encoding(self):
        entries = p.registry(STORE)
        for name, count in [(p.V1, 20), (p.V2, 32)]:
            profile, bundles = entries[name]
            self.assertEqual(len(profile["evidence"]["cases"]), count)
            self.assertEqual(p.declaration(name, bundles), profile)
            body = profile.copy()
            identity = body.pop("profile_identity")
            raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(sha256(b"PQCR/profile/v2\x00" + raw).hexdigest(), identity)
            cmd = self.cli("show", name)
            self.assertEqual(cmd.returncode, 0)
            self.assertEqual(cmd.stdout, (STORE / (name + ".json")).read_bytes())
        self.assertNotEqual(entries[p.V1][0]["trust"], entries[p.V2][0]["trust"])
        self.assertEqual(json.loads(self.cli("check").stdout)["providers"], "NOT_RUN")
        self.assertNotEqual(self.cli("probe").returncode, 0)

    def test_rehashed_invalid_declarations(self):
        for field, value in [
            ("schema", "pqcr.profile.v3"), ("canonicalization", "unknown"),
            ("profile_revision", 2), ("status", "REVOKED"), ("supersedes", p.V1),
            ("self_hash_exclusion", "trust"), ("extension", "ignored"),
            ("cryptography.signature_encoding", "raw-or-DER"),
            ("cryptography.key_encoding", "auto"), ("cryptography.public_key_bytes", 0),
            ("cryptography.parameter_set", "other"), ("cryptography.context_hex", "00"),
            ("cryptography.prehash", "auto"), ("cryptography.extra", "unknown"),
            ("archive.members", ["../manifest.txt"]), ("archive.paths", "follow-links"),
            ("archive.decision_order", p.STAGES[::-1]), ("archive.payload_bytes", [0, 4097]),
            ("trust.source", "evidence/PQCR-200/archive/A/public.key"),
            ("trust.pin_set_sha256", "0" * 64), ("trust.rotation", "automatic"),
            ("fixtures.mutations", []), ("fixtures.source", "../external"),
            ("capability.output", "truthy"), ("capability.probe", "none"),
            ("evidence.cases", []), ("evidence.exclude", []),
        ]:
            with self.subTest(field=field):
                obj = json.loads(self.raw)
                key, _, child = field.partition(".")
                target = obj[key] if child else obj
                target[child or key] = value
                obj["profile_identity"] = p.identity(obj)
                self.path.write_bytes(canonical(obj))
                with self.assertRaises(CheckError):
                    p.registry(self.directory)

    def test_missing_pin_and_duplicate_case(self):
        for mutate in ("pin", "trust", "case"):
            obj = json.loads(self.raw)
            if mutate == "pin":
                del obj["trust"]["pin_set_sha256"]
            elif mutate == "trust":
                del obj["trust"]
            else:
                cases = obj["evidence"]["cases"]
                cases[1] = cases[0]
            obj["profile_identity"] = p.identity(obj)
            self.path.write_bytes(canonical(obj))
            with self.assertRaises(CheckError):
                p.registry(self.directory)

    def test_noncanonical_duplicate_and_identity_drift(self):
        for data in (b"\xff", b"[]", b" " + self.raw, self.raw + b"\n", b"x" * 65537,
                     self.raw.replace(b'"mode":"pure"', b'"mode":"pure","mode":"pure"'),
                     self.raw.replace(b'"profile_revision":1', b'"profile_revision":true'),
                     self.raw.replace(b'"ADMITTED"', b'"UNTRUSTED_SENTINEL"')):
            self.path.write_bytes(data)
            with self.assertRaises(CheckError):
                p.registry(self.directory)
        result = self.cli("check", "--directory", self.directory)
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertNotIn(b"SENTINEL", result.stderr)

    def test_duplicate_id_missing_extra_and_link(self):
        self.path.write_bytes((STORE / "archive-v1.json").read_bytes())
        with self.assertRaisesRegex(CheckError, "duplicate"):
            p.registry(self.directory)
        self.path.unlink()
        with self.assertRaises(CheckError):
            p.registry(self.directory)
        self.path.symlink_to(STORE / self.path.name)
        with self.assertRaises(CheckError):
            p.registry(self.directory)
        self.path.unlink()
        self.path.write_bytes(self.raw)
        (self.directory / "unexpected").touch()
        with self.assertRaises(CheckError):
            p.registry(self.directory)

    def test_changed_evidence_never_admits(self):
        for name in ("evidence/PQCR-001A", "evidence/PQCR-200", "tests/vectors"):
            shutil.copytree(ROOT / name, self.work / name)
        for name in ("001A/archive/report.json", "001A/archive/B/manifest.sig", "200/pins.json",
                     "200/archive/A/public.key", "200/archive/A/manifest.sig", "200/admission.json"):
            path = self.work / "evidence" / ("PQCR-" + name)
            data = path.read_bytes()
            path.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
            with self.subTest(name=name), self.assertRaises(CheckError):
                p.registry(STORE, self.work)
            path.write_bytes(data)
        directory = self.work / "evidence/PQCR-200/archive"
        shutil.rmtree(directory)
        directory.symlink_to(PUBLIC / "archive")
        with self.assertRaises(CheckError):
            p.registry(STORE, self.work)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.entries = p.registry(STORE)

    def test_same_bytes_and_all_stages(self):
        for name, path in [(p.V1, "import-probe.json"), (p.V2, "admission.json")]:
            profile, bundles = self.entries[name]
            report = json.loads((PUBLIC / path).read_bytes())
            known = {(f["public.key"], f["manifest.txt"], f["manifest.sig"]) for f in bundles.values()}
            def verify(self, key, manifest, signature):
                return (key, manifest, signature) in known
            def capability(provider, vectors):
                return report["providers"][provider.label]
            with patch.object(probe, "capability", capability), patch.object(p.archive.Provider, "verify", verify):
                result = probe.run(profile, bundles)
            self.assertEqual(canonical(result), (PUBLIC / path).read_bytes())
            self.assertEqual(result["summary"]["matched"], len(profile["evidence"]["cases"]))

    def test_boundary_cases_are_independent(self):
        profile, bundles = self.entries[p.V2]
        def sample(case):
            return probe.specimen(bundles, p.V2, "A", case)
        self.assertEqual(len(sample("original")["sample.txt"]), 4096)
        self.assertEqual(len(sample("oversize-payload")["sample.txt"]), 4097)
        self.assertEqual(len(sample("changed-payload")["sample.txt"]), 4096)
        self.assertNotEqual(sample("original")["sample.txt"], sample("changed-payload")["sample.txt"])
        self.assertEqual(len(sample("short-signature")["manifest.sig"]), 3308)
        self.assertEqual(profile, p.declaration(p.V2, bundles))

    def test_unavailable_errors_and_bad_controls_block_matches(self):
        for status, field in [("UNSUPPORTED", "unsupported"), ("EXECUTION_ERROR", "execution_error"),
                              ("CONTROL_FAILURE", "unexecuted")]:
            with patch.object(probe, "capability", return_value=dict(status=status)):
                report = probe.run(*self.entries[p.V2])
            self.assertEqual(report["summary"][field], 32)
            self.assertNotEqual(report["status"], "MATCH")
        with patch.object(p.archive.Provider, "call", side_effect=TimeoutError("SENTINEL")):
            result = probe.run(*self.entries[p.V2])
        self.assertEqual(result["summary"]["execution_error"], 32)
        self.assertNotIn(b"SENTINEL", canonical(result))

    def test_cli_propagates_unsuccessful_probe(self):
        code = """
import runpy, sys
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
with patch('pqcr.archive.Provider.call', side_effect=NotImplementedError):
    runpy.run_path(sys.argv[0], run_name='__main__')
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code,
                                 ROOT / "src", ROOT / "scripts/profiles.py", "probe", p.V2],
                                capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["summary"]["unsupported"], 32)
