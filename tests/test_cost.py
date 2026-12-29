"""The standard-library suite audits evidence without requiring OpenSSL 3.5."""

from contextlib import nullcontext
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cost"))

import bench
import corpus
import measure

RETAINED = ROOT / "evidence/PQCR-003"
IDENTITY = "27e191cf4d6fc110bf4f5a83f3d083823ae3464918e29b286ba30a1c5db8998c"


class CostTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "run"

    def test_pairing_and_encoded_sizes(self):
        for workload, size in zip(corpus.WORKLOADS, [0, 1048576, 8388608]):
            a, b = [corpus.load(name, workload) for name in corpus.SIZES]
            self.assertEqual(a.files, b.files)
            self.assertEqual(a.message, b.message)
            self.assertEqual(a.describe()["payload_bytes"], size)
            self.assertEqual((len(a.key), len(a.signature)), (1952, 3309))
            self.assertEqual((len(b.key), len(b.signature)), (48, 16224))
        self.assertEqual(corpus.manifest(()),
                         (ROOT / "studies/PQCR-001/public/manifest.txt").read_bytes())

    def test_pinned_inputs(self):
        shutil.copytree(corpus.FIXTURES, self.folder)
        key = self.folder / "ML-DSA-65.key"
        key.write_bytes(measure.flipped(key.read_bytes()))
        with self.assertRaises(ValueError):
            corpus.load("ML-DSA-65", "small", self.folder)
        key.unlink()
        key.symlink_to(corpus.FIXTURES / key.name)
        with self.assertRaises(ValueError):
            corpus.load("ML-DSA-65", "small", self.folder)

    def test_nearest_rank_and_bounds(self):
        values = list(range(201, 0, -1))
        self.assertEqual(bench.statistics(values), {"median": 101, "p95": 191, "p99": 199})
        for samples in (values[:-1], values + [1], [0] * 201, [True] * 201, [-1] * 201):
            with self.assertRaises(bench.CheckError):
                bench.statistics(samples)

    def test_retained_stats_and_coverage(self):
        data, _ = bench.verify(RETAINED, IDENTITY)
        self.assertEqual(len(data["rows"]), 6)
        self.assertEqual(sum(map(len, data["preflight"].values())), 28)
        self.assertEqual(data["samples_per_scope"], 201)
        self.assertEqual(data["warmup_per_scope"], 10)

    def test_inventory_and_identity(self):
        shutil.copytree(RETAINED, self.folder)
        with self.assertRaises(bench.CheckError):
            bench.verify(self.folder, "0" * 64)
        (self.folder / "unknown").touch()
        with self.assertRaises(bench.CheckError):
            bench.verify(self.folder, IDENTITY)
        with self.assertRaises(FileExistsError):
            bench.run(self.folder)

    def test_rehashed_claim_drift(self):
        shutil.copytree(RETAINED, self.folder)
        original = json.loads((RETAINED / "report.json").read_bytes())
        for edit in (lambda r: r["rows"][0]["signature_ns"].update(median=1),
                     lambda r: r["rows"].reverse(),
                     lambda r: r["preflight"].pop("ML-DSA-65.small"),
                     lambda r: r.update(warmup_per_scope=0)):
            data = json.loads(json.dumps(original))
            edit(data)
            raw = bench.canonical(data)
            (self.folder / "report.json").write_bytes(raw)
            with self.assertRaises(bench.CheckError):
                bench.verify(self.folder, corpus.digest(raw))

    def test_inadmissible_samples_even_with_updated_digest(self):
        shutil.copytree(RETAINED, self.folder)
        path = self.folder / "ML-DSA-65.small.json"
        for edit in (lambda r: r["signature_ns"].pop(),
                     lambda r: r["controls"].update(changed_signature="ACCEPT"),
                     lambda r: r.update(peak_rss_kib=0),
                     lambda r: r.update(openssl="other"),
                     lambda r: r["inputs"].update(manifest_bytes=1)):
            data = json.loads((RETAINED / path.name).read_bytes())
            edit(data)
            path.write_bytes(bench.canonical(data))
            report = json.loads((RETAINED / "report.json").read_bytes())
            report["rows"][0]["raw_sha256"] = corpus.digest(path.read_bytes())
            raw = bench.canonical(report)
            (self.folder / "report.json").write_bytes(raw)
            with self.assertRaises(bench.CheckError):
                bench.verify(self.folder, corpus.digest(raw))

    def test_check_cli_fails_on_provider_errors(self):
        # Exercise the entry point without depending on the host's OpenSSL version.
        script = """
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.argv.pop(0)
sys.path.insert(0, str(Path(sys.argv[0]).parent))
import evp
with patch.object(evp, "OpenSSL") as provider:
    provider.return_value.version = "stub"
    provider.return_value.key.side_effect = evp.ProviderError
    runpy.run_path(sys.argv[0], run_name="__main__")
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                 str(ROOT / "cost/bench.py"), "check"], capture_output=True)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(json.loads(result.stdout)["controls"],
                         {name: "PROVIDER_ERROR" for name in bench.contract()})
        self.assertEqual(result.returncode, 1)

    def test_global_gate_stops_timing_and_retains_failure(self):
        provider = Mock(version="stub", flags="stub")
        provider.key.return_value = nullcontext(None)
        provider.verify.return_value = True  # falsely accepts modified messages
        with patch.object(bench, "OpenSSL", return_value=provider), patch.object(bench, "worker") as w:
            with self.assertRaises(bench.CheckError):
                bench.run(self.folder)
            w.assert_not_called()
        failure = json.loads((self.folder / "failure.json").read_bytes())
        self.assertEqual(len(failure["preflight"]), 6)
        self.assertFalse((self.folder / "report.json").exists())

    def test_missing_capability(self):
        with patch.object(bench, "OpenSSL", side_effect=OSError):
            with self.assertRaises(bench.CheckError):
                bench.run(self.folder)
        self.assertTrue((self.folder / "failure.json").exists())

    def test_malformed_result_is_no_rejection(self):
        item = corpus.load("ML-DSA-65", "small")
        provider = Mock()
        provider.key.return_value = nullcontext(None)
        provider.verify.return_value = None
        with self.assertRaises(bench.ProviderError):
            measure.archive_check(provider, item)

    def test_timed_failure_keeps_only_completed_samples(self):
        item = corpus.load("ML-DSA-65", "small")
        provider = Mock()
        provider.key.return_value = nullcontext(None)
        provider.verify.side_effect = [True] * (2 * (measure.WARMUP + 1)) + [False]
        result = {key: [] for key in measure.SCOPES}
        with patch.object(measure, "controls", return_value=measure.expected("small")):
            with self.assertRaises(ValueError):
                measure.measure(provider, item, result)
        self.assertEqual([len(result[k]) for k in measure.SCOPES], [1, 1])
