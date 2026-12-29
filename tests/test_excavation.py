import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr import excavation as lab
from pqcr.plan import matrix


class ExcavationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for folder in ("docs", "studies", "scripts", "src"):
            shutil.copytree(ROOT / folder, self.root / folder)
        self.sample = self.root / lab.SAMPLE_DIR

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-I", "-B", self.root / "scripts/pqcr.py", *args],
            cwd=self.root.parent, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertEqual(result.stdout, b"")
        else:
            self.assertEqual(result.stderr, b"")
        return result

    def test_clean_checkout_from_other_directory(self):
        self.assertIn(b"no providers run", self.cli("check").stdout)
        self.assertEqual(self.cli("donors").stdout, (ROOT / lab.REGISTER).read_bytes())
        self.assertEqual((self.sample / "sample.txt").read_bytes(), b"PQCR sample 01\n")
        self.assertEqual((self.sample / "manifest.txt").read_bytes(),
                         b"13ff848cc7c6f51faef679254c9f91fc098b185972c291e74bce675010863f5a  sample.txt\n")

    def test_plan_drift(self):
        with (self.root / lab.PLAN).open("ab") as stream:
            stream.write(b"\n")
        self.assertIn(b"SHA-256 mismatch", self.cli("check", code=1).stderr)

    def test_register_drift(self):
        (self.root / lab.REGISTER).write_bytes(b"{}")
        self.assertIn(b"SHA-256 mismatch", self.cli("donors", code=1).stderr)

    def test_donor_contract(self):
        records = lab.register(ROOT)["donors"]
        self.assertEqual(sum(len(d["files"]) for d in records), 15)
        for donor in records:
            self.assertEqual(set(donor), {"commit", "repository", "license", "files"})
            self.assertRegex(donor["commit"], r"^[a-f0-9]{40}$")
            self.assertIn(donor["license"], {"MPL-2.0", "Apache-2.0"})
            for name, digest in donor["files"].items():
                self.assertRegex(digest, r"^[a-f0-9]{64}$")
                lab.local_path(self.root, name)

    def test_local_donor_is_only_read(self):
        path = self.root / "module.py"
        raw = b'raise RuntimeError("never execute")'
        path.write_bytes(raw)
        donor = {"files": {"module.py": hashlib.sha256(raw).hexdigest()}}
        self.assertEqual(lab.check_source(self.root, donor), 1)
        path.write_bytes(raw + b"\n")
        with self.assertRaises(lab.CheckError):
            lab.check_source(self.root, donor)

    def test_missing_local_donor(self):
        self.assertIn(b"missing", self.cli("verify-source", "OPT", self.root, code=1).stderr)

    def test_unsafe_inventory_names(self):
        for path in ("", "/abs", "../outside", "a//b", "./sample", "x\\y", "a/.."):
            with self.subTest(path=path), self.assertRaises(lab.CheckError):
                lab.local_path(self.root, path)

    def test_extra_file_is_not_disclosed(self):
        (self.sample / "SECRET_SENTINEL").write_bytes(b"PRIVATE_SENTINEL")
        result = self.cli("matrix", code=1)
        self.assertNotIn(b"SENTINEL", result.stderr)

    def test_missing_or_changed_samples(self):
        for name in ("sample.txt", "manifest.txt"):
            path = self.sample / name
            original = path.read_bytes()
            for data in (None, b"", b"x" + original[1:], original + b"\n"):
                with self.subTest(name=name, data=data):
                    if data is None:
                        path.unlink()
                    else:
                        path.write_bytes(data)
                    with self.assertRaises(lab.CheckError):
                        lab.check_sample(self.root)
            path.write_bytes(original)

    def test_symlink_to_identical_file(self):
        path = self.sample / "manifest.txt"
        dest = path.rename(self.root / "identical")
        path.symlink_to(dest)
        with self.assertRaisesRegex(lab.CheckError, "link"):
            lab.check_sample(self.root)

    def test_nested_link_rejected(self):
        target = self.sample.rename(self.root / "public-copy")
        self.sample.symlink_to(target, target_is_directory=True)
        with self.assertRaisesRegex(lab.CheckError, "link"):
            lab.check_sample(self.root)


class PlanTests(unittest.TestCase):
    def test_exact_plan(self):
        plan = matrix()
        self.assertEqual(set(plan), {"schema", "status", "rows"})
        self.assertEqual(plan["schema"], "pqcr.plan.v1")
        self.assertEqual(plan["status"], "PLANNED")
        rows = plan["rows"]
        self.assertEqual(len(rows), 20)
        self.assertEqual(len({row["id"] for row in rows}), 20)
        self.assertEqual(sum(row["expected_decision"] == "ACCEPT" for row in rows), 4)
        stages = {"original": None, "changed-payload": "PAYLOAD_DIGEST",
                  "changed-manifest": "SIGNATURE", "unexpected-signer": "KEY_TRUST",
                  "missing-signature": "REQUIRED_INPUT"}
        for direction in ("AA", "AB", "BA", "BB"):
            for case, failure in stages.items():
                self.assertIn({
                    "id": f"PQCR-001.{direction}.{case}",
                    "expected_signer": direction[0], "verifier": direction[1],
                    "case": case, "expected_first_failure": failure,
                    "expected_decision": "REJECT" if failure else "ACCEPT",
                }, rows)

    def test_cli_repeatability(self):
        command = [sys.executable, "-I", "-B", ROOT / "scripts/pqcr.py", "matrix"]
        first = subprocess.check_output(command, timeout=10)
        self.assertEqual(first, subprocess.check_output(command, timeout=10))
        self.assertEqual(json.loads(first), matrix())
