"""PQCR-202 portable snapshot and independent trust-boundary controls."""
from copy import copy
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package as pkg

DATA = ROOT / "evidence/PQCR-202"
ZIP = DATA / "PQCR-202-v1.zip"
PIN = "0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07"
KEY = "1141bdcece99644c1d74f44f8849dcc338c092f6c81eaec640a3aa77e9b29b4c"


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.files = pkg.unpack(ZIP.read_bytes())

    def invoke(self, script, *args):
        return subprocess.run([sys.executable, "-I", "-B", "-S", script, *args],
                              cwd=self.work, capture_output=True, timeout=90)

    def test_two_detached_transfers_and_rebuild(self):
        self.assertEqual(pkg.digest(ZIP.read_bytes()), PIN)
        expected = (DATA / "result.json").read_bytes()
        for name in ("first", "second"):
            target = self.work / name
            target.mkdir()
            verifier = shutil.copyfile(pkg.HERE, target / "reader.py")
            copy = shutil.copyfile(ZIP, target / "copy.zip")
            restored = target / "restored"
            result = self.invoke(verifier, "verify", copy, "--sha256", PIN, "--restore", restored)
            self.assertEqual((result.returncode, result.stdout), (0, expected))
            copy.unlink()
            result = self.invoke(verifier, "verify", restored, "--sha256", PIN)
            self.assertEqual((result.returncode, result.stdout), (0, expected))
        rebuilt = self.work / "rebuilt.zip"
        result = self.invoke(restored / pkg.READER, "build", rebuilt)
        self.assertEqual((result.returncode, result.stdout), (0, expected))
        self.assertEqual(rebuilt.read_bytes(), ZIP.read_bytes())

    def test_history_and_incomplete_outcomes_retained(self):
        obj = pkg.verify(self.files)
        history = {r["label"]: r for r in obj["evidence"]["records"]}
        self.assertEqual(history["R1a"]["outcome"], "UNSUPPORTED")
        self.assertEqual(history["R1b"]["corrects"], history["R1a"]["identity"])
        self.assertEqual(history["R1b"]["reason"], "SETUP")
        self.assertEqual(sum(r["status"] != "MATCH" for r in obj["evidence"]["runs"]), 2)
        for member in obj["members"]:
            name = member["path"]
            self.assertEqual(self.files[name], (ROOT / name).read_bytes())
            self.assertEqual(member["visibility"], "PUBLIC")
            self.assertIn(member["notice"], self.files)
        self.assertNotIn(pkg.MANIFEST, {m["path"] for m in obj["members"]})

    def test_transport_pin_before_decode(self):
        with patch.object(pkg, "unpack") as unpack:
            with self.assertRaisesRegex(pkg.Invalid, "TRANSPORT_PIN"):
                pkg.load(ZIP, "0" * 64)
            unpack.assert_not_called()

    def test_altered_payloads_rejected_before_execution(self):
        with patch.object(pkg, "audit") as run:
            for mutation in ("missing", "added", "renamed", "changed", "truncated", "parent",
                             "absolute", "backslash", "cache", "reader", "index", "private"):
                files = self.files.copy()
                with self.subTest(mutation=mutation):
                    if mutation == "missing":
                        del files["LICENSE"]
                    elif mutation == "renamed":
                        files["license"] = files.pop("LICENSE")
                    elif mutation == "changed":
                        files["LICENSE"] = b"!" + files["LICENSE"][1:]
                    elif mutation == "truncated":
                        files["LICENSE"] = files["LICENSE"][:-1]
                    elif mutation == "reader":
                        files["package/audit.py"] = b"raise RuntimeError('SENTINEL')"
                    elif mutation == "index":
                        files[pkg.INDEX] = b""
                    elif mutation == "private":
                        files["LICENSE"] = b"PQCR_SHARED_SECRET_SENTINEL"
                    else:
                        path = {"added": "extra.txt", "parent": "../escape", "absolute": "/escape",
                                "backslash": "a\\b", "cache": "__pycache__/item.pyc"}[mutation]
                        files[path] = b"SENTINEL"
                    # A new transport digest cannot approve a modified public snapshot.
                    archive = self.work / "changed.zip"
                    archive.write_bytes(pkg.pack(files))
                    with self.assertRaises(pkg.Invalid):
                        pkg.load(archive, pkg.digest(archive.read_bytes()))
            run.assert_not_called()

    def test_directory_closure_and_link_policy(self):
        folder = self.work / "copy"
        pkg.stage(self.files, folder)
        extra = folder / "unexpected"
        extra.mkdir()
        with self.assertRaisesRegex(pkg.Invalid, "CLOSURE"):
            pkg.collect(folder)
        extra.rmdir()
        extra.symlink_to(ROOT / "LICENSE")
        with self.assertRaisesRegex(pkg.Invalid, "CLOSURE"):
            pkg.collect(folder)
        extra.unlink()
        (folder / "LICENSE").unlink()
        (folder / "LICENSE").symlink_to(ROOT / "LICENSE")
        with self.assertRaisesRegex(pkg.Invalid, "LINK"):
            pkg.collect(folder)
        alias = self.work / "alias"
        alias.symlink_to(ZIP)
        with self.assertRaisesRegex(pkg.Invalid, "LINK"):
            pkg.load(alias, PIN)

    def test_resealed_manifest_drift(self):
        for change in ("hash", "size", "visibility", "notice", "schema", "duplicate",
                       "profile", "receipt", "cbom", "cycle", "orphan", "reason"):
            with self.subTest(change=change):
                obj = json.loads(self.files[pkg.MANIFEST])
                del obj["package_identity"]
                member = obj["members"][0]
                evidence = obj["evidence"]
                records = evidence["records"]
                if change == "hash":
                    member["sha256"] = "0" * 64
                elif change == "size":
                    member["bytes"] += 1
                elif change in ("visibility", "notice"):
                    member[change] = "changed"
                elif change == "schema":
                    obj["schema"] = "pqcr.package.v9"
                elif change == "duplicate":
                    obj["members"].append(member)
                elif change in ("profile", "receipt", "cbom"):
                    field = {"profile": "profile_identity", "receipt": "receipt_identity",
                             "cbom": "cbom_sha256"}[change]
                    evidence["runs"][0][field] = "0" * 64
                elif change == "cycle":
                    records[0].update(corrects=records[1]["identity"], reason="SETUP")
                elif change == "orphan":
                    records[1]["corrects"] = "0" * 64
                else:
                    records[1]["reason"] = "RECHECK"
                files = dict(self.files)
                files[pkg.MANIFEST] = pkg.encode(pkg.seal(obj))
                expected = {"cycle": "CORRECTION_CYCLE", "orphan": "MISSING_PARENT"}.get(
                    change, "MANIFEST|EVIDENCE_LINKS")
                with self.assertRaisesRegex(pkg.Invalid, expected):
                    pkg.verify(files)

    def test_noncanonical_manifest_and_zip(self):
        for raw in [b" " + self.files[pkg.MANIFEST], b'{"schema":"duplicate",' + self.files[pkg.MANIFEST][1:]]:
            with self.assertRaises(pkg.Invalid):
                pkg.verify(dict(self.files, **{pkg.MANIFEST: raw}))
        with self.assertRaisesRegex(pkg.Invalid, "ZIP_ENCODING"):
            pkg.unpack(ZIP.read_bytes() + b"appended")
        for duplicate in (False, True):
            buf = BytesIO()
            with ZipFile(buf, "w") as z:
                info = ZipInfo("LICENSE")
                info.external_attr = (0o100644 if duplicate else 0o120777) << 16
                z.writestr(info, b"data")
                if duplicate:
                    with self.assertWarns(UserWarning):
                        z.writestr(copy(info), b"data")
            with self.assertRaises(pkg.Invalid):
                pkg.unpack(buf.getvalue())

    def test_separate_assurance_and_no_restore_on_failure(self):
        restored = self.work / "restored"
        for key, state in [(KEY, "UNAVAILABLE"), ("0" * 64, "FAILED")]:
            proc = self.invoke(pkg.HERE, "verify", ZIP, "--sha256", PIN, "--restore", restored,
                               "--signature", DATA / "research.sig", "--key", DATA / "research.key",
                               "--key-sha256", key)
            self.assertEqual(proc.returncode, 1)
            obj = json.loads(proc.stdout)
            self.assertEqual(obj["status"], "PACKAGE_VERIFIED")
            self.assertEqual(obj["assurance"], state)
            self.assertFalse(restored.exists())

    def test_publication_refuses_replacement_and_suppresses_raw_input(self):
        target = self.work / "existing"
        target.write_bytes(b"SENTINEL")
        proc = self.invoke(pkg.HERE, "build", target)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(target.read_bytes(), b"SENTINEL")
        proc = self.invoke(pkg.HERE, "verify", target, "--sha256", pkg.digest(target.read_bytes()))
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(json.loads(proc.stdout)["status"], "PACKAGE_FAILED")
        self.assertNotIn(b"SENTINEL", proc.stdout + proc.stderr)
