"""PQCR-000B regression checks. Only synthetic inputs are used."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr import ledger, receipt
from pqcr.excavation import CheckError

FIXTURES = ROOT / "tests/fixtures/ledger"
INPUT = (FIXTURES / "attempt.json").read_bytes()
GOLDEN = (FIXTURES / "golden.json").read_bytes()
IDENTITY = "23138026c1046c891a50683733489c746aacdbf428e76a9f049b56ea181b25e9"


def encode(value):
    return json.dumps(value).encode()


def rehash(record):
    """Give a deliberately inconsistent body a matching checksum."""
    record.pop("receipt_identity")
    record["receipt_identity"] = hashlib.sha256(
        b"PQCR/receipt/v1\0" + receipt.canonical(record)).hexdigest()
    return receipt.canonical(record)


class ReceiptTests(unittest.TestCase):
    def test_golden_bytes_and_self_exclusion(self):
        self.assertEqual(receipt.seal(INPUT), GOLDEN)
        record = receipt.verify(GOLDEN)
        self.assertEqual(record["self_hash_exclusion"], "receipt_identity")
        self.assertEqual(record.pop("receipt_identity"), IDENTITY)
        self.assertEqual(hashlib.sha256(b"PQCR/receipt/v1\0" +
                                       receipt.canonical(record)).hexdigest(), IDENTITY)
        self.assertIn("A → B".encode(), GOLDEN)
        self.assertEqual(len(GOLDEN), 6702)

    def test_unicode_and_order(self):
        value = {"z": ["é", "e\u0301", "→", "🌏"], "a": [0, None, "\n"]}
        expected = '{"a":[0,null,"\\n"],"z":["é","e\u0301","→","🌏"]}'.encode()
        self.assertEqual(receipt.canonical(value), expected)
        self.assertEqual(receipt.canonical(receipt.parse(encode(value))), expected)
        self.assertEqual(receipt.seal(encode(dict(reversed(json.loads(INPUT).items())))), GOLDEN)

    def test_invalid_json_profile(self):
        for raw in (b"\xff", b"\xef\xbb\xbf{}", b'{"a":{"x":1,"x":2}}', b'{"a":1,"\\u0061":2}',
                    b'"\\ud800"', b'-1', b'-0', b'0.5', b'1e1', b'NaN', b'Infinity',
                    b'9007199254740992', b'false', b'{"\\u00e9":1}', b'{}{}',
                    b"[" * 13 + b"]" * 13, b' ' * 65537):
            with self.subTest(raw=raw[:30]), self.assertRaises(CheckError):
                receipt.parse(raw)
        self.assertIsInstance(receipt.parse(b"[" * 12 + b"]" * 12), list)
        for value in (True, 0.5, 2**53, -1, {"é": "x"}, "\udfff"):
            with self.assertRaises(CheckError):
                receipt.canonical(value)

    def test_exact_categories_and_stage_mismatch(self):
        record = receipt.verify(GOLDEN)
        self.assertEqual(record["summary"], dict(planned=20, matched=15, mismatched=2,
                                                 execution_error=1, unsupported=1, unexecuted=1))
        rows = {r["id"]: r["classification"] for r in record["results"]}
        self.assertEqual(rows["PQCR-001.AA.changed-payload"], "mismatched")
        self.assertEqual(rows["PQCR-001.AB.changed-manifest"], "execution_error")

    def test_coverage_and_order(self):
        for change in ("duplicate", "omit", "foreign", "swap", "extra"):
            attempt = json.loads(INPUT)
            rows = attempt["observations"]
            if change == "duplicate":
                rows[1] = rows[0]
            elif change == "omit":
                rows.pop()
            elif change == "foreign":
                rows[0]["id"] = "elsewhere"
            elif change == "swap":
                rows.reverse()
            else:
                rows.append(rows[0])
            with self.subTest(change=change), self.assertRaises(CheckError):
                receipt.seal(encode(attempt))

    def test_closed_schema(self):
        for patch_data in ({"schema": "future"}, {"raw": "extra"}, {"run_id": "../x"},
                           {"run_id": []}, {"observations": None}, {"correction": {}},
                           {"correction": {"parent": "../x", "reason": "STAGE"}},
                           {"correction": {"parent": "0"*64, "reason": "OTHER"}}):
            with self.subTest(fields=list(patch_data)), self.assertRaises(CheckError):
                receipt.seal(encode({**json.loads(INPUT), **patch_data}))

    def test_invalid_status_combinations(self):
        for i, change in [(0, {"first_failure": "SIGNATURE"}), (1, {"first_failure": None}),
                          (1, {"first_failure": "ANY"}), (0, {"decision": "INVALID"}),
                          (0, {"details": "SECRET"}), (7, {"reason": "NOT_RUN"}),
                          (7, {"decision": "REJECT"}), (7, {"status": []})]:
            attempt = json.loads(INPUT)
            attempt["observations"][i].update(change)
            with self.subTest(index=i, change=change), self.assertRaises(CheckError):
                receipt.seal(encode(attempt))

    def test_all_unexecuted_retained(self):
        attempt = json.loads(INPUT)
        attempt["observations"] = [dict(id=row["id"], status="UNEXECUTED", reason="NOT_RUN")
                                   for row in attempt["observations"]]
        result = receipt.verify(receipt.seal(encode(attempt)))
        self.assertEqual(result["summary"]["unexecuted"], 20)
        self.assertEqual(result["summary"]["matched"], 0)

    def test_equivalent_or_modified_bytes_rejected(self):
        for raw in (GOLDEN + b"\n", encode(json.loads(GOLDEN)),
                    GOLDEN.replace("→".encode(), b"\\u2192"),
                    GOLDEN.replace(b"fixture-001", b"fixture-002"),
                    GOLDEN.replace(IDENTITY.encode(), b"0" * 64)):
            with self.assertRaises(CheckError):
                receipt.verify(raw)

    def test_rehashed_invalid_claims_rejected(self):
        for mutate in (
            lambda r: r.update(scope="OBSERVED"),
            lambda r: r.update(self_hash_exclusion="summary"),
            lambda r: r.update(secret="PRIVATE"),
            lambda r: r["summary"].update(matched=16, mismatched=1),
            lambda r: r["public_artifacts"][0].update(sha256="0"*64),
            lambda r: r["results"][1].update(expected_first_failure="SIGNATURE"),
            lambda r: r["results"][7].update(classification="matched"),
            lambda r: r["limitations"].clear(),
            lambda r: r["results"].pop(),
            lambda r: r.update(plan_sha256="0"*64),
        ):
            record = json.loads(GOLDEN)
            mutate(record)
            with self.assertRaises(CheckError):
                receipt.verify(rehash(record))


class LedgerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.identity = ledger.add(self.root, INPUT)
        self.path = self.root / (self.identity + ".json")

    def correction(self, parent=IDENTITY):
        attempt = json.loads(INPUT)
        attempt["correction"] = {"parent": parent, "reason": "STAGE"}
        attempt["observations"][1]["first_failure"] = "PAYLOAD_DIGEST"
        return attempt

    def test_correction_retains_history(self):
        revised = ledger.add(self.root, encode(self.correction()))
        self.assertNotEqual(revised, IDENTITY)
        self.assertEqual(self.path.read_bytes(), GOLDEN)
        report = ledger.replay(self.root, revised)
        self.assertEqual(report["chain_length"], 2)
        self.assertEqual(report["summary"]["matched"], 16)
        self.path.unlink()
        with self.assertRaises(CheckError):
            ledger.replay(self.root, revised)

    def test_invalid_link(self):
        for change in ({"run_id": "other"}, {"observations": json.loads(INPUT)["observations"]}):
            with self.assertRaises(CheckError):
                ledger.add(self.root, encode({**self.correction(), **change}))
        with self.assertRaises(CheckError):
            ledger.add(self.root, encode(self.correction("a"*64)))
        with patch.object(ledger, "MAX_CHAIN", 1), self.assertRaises(CheckError):
            ledger.add(self.root, encode(self.correction()))
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_wrong_filename_and_symlink(self):
        other = self.root / ("0"*64 + ".json")
        other.write_bytes(GOLDEN)
        with self.assertRaises(CheckError):
            ledger.replay(self.root, "0"*64)
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaises(CheckError):
            ledger.replay(self.root, IDENTITY)

    def test_no_replace_or_partial_publication(self):
        with self.assertRaises(CheckError):
            ledger.add(self.root, INPUT)
        with patch("os.link", side_effect=OSError), self.assertRaises(OSError):
            ledger.add(self.root, encode(self.correction()))
        self.assertEqual(list(self.root.iterdir()), [self.path])
        self.assertEqual(self.path.read_bytes(), GOLDEN)

    def test_cli_roundtrip_and_redaction(self):
        cmd = [sys.executable, "-I", "-B", ROOT / "scripts/pqcr.py", "ledger"]
        self.path.unlink()
        identity = subprocess.check_output(cmd + ["add", self.root, FIXTURES / "attempt.json"],
                                           timeout=10).decode().strip()
        self.assertEqual(identity, IDENTITY)
        self.assertEqual(json.loads(subprocess.check_output(
            cmd + ["verify", self.root, identity], timeout=10))["scope"], "SYNTHETIC")
        self.path.write_bytes(b'{"secret":"DO_NOT_ECHO"}')
        failed = subprocess.run(cmd + ["verify", self.root, identity], capture_output=True, timeout=10)
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stdout, b"")
        self.assertNotIn(b"DO_NOT_ECHO", failed.stderr)
        self.assertNotIn(b"Traceback", failed.stderr)
