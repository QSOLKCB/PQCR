"""PQCR-001A. Real ML-DSA-65 study over a fixed public archive."""

from collections import Counter
import hashlib
from pathlib import Path
import platform
import subprocess
import sys

from . import glass, ledger, receipt
from .excavation import CheckError, MANIFEST, SAMPLE, pinned_bytes, read_public
from .plan import matrix
from .receipt import canonical, require

ROOT = Path(__file__).resolve().parents[2]
WORKER = ROOT / "scripts/provider.py"
VECTORS = "tests/vectors/ml-dsa-65.json"
VECTOR_SHA = "4ddfbbd7eba7fff4a671dc4983f06fdb9109b8c784da4929a4543f01414b54cb"
PROVIDERS = {"A": "cryptography-50.0.0/OpenSSL", "B": "pqcrypto-0.3.4/PQClean"}
LENGTHS = {"public.key": 1952, "manifest.sig": 3309, "sample.txt": len(SAMPLE),
           "manifest.txt": len(MANIFEST)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Provider:
    def __init__(self, label):
        self.label = label
        self.calls = []

    def call(self, operation, data=b""):
        event = {"provider": self.label, "operation": operation, "input_bytes": len(data)}
        self.calls.append(event)
        try:
            process = subprocess.run(
                [sys.executable, "-I", "-B", str(WORKER), self.label, operation],
                input=data, capture_output=True, timeout=15, env={},
            )
        except subprocess.TimeoutExpired:
            event["failure"] = "TIMEOUT"
            raise TimeoutError from None
        except OSError:
            event["failure"] = "SPAWN_ERROR"
            raise
        event.update(exit_code=str(process.returncode), output_bytes=len(process.stdout),
                     stderr_sha256=digest(process.stderr))
        if process.returncode == 3:
            raise NotImplementedError
        if process.returncode:
            raise OSError
        return process.stdout

    def verify(self, key, message, signature):
        require(len(key) == 1952 and len(signature) == 3309, "invalid public encoding")
        return {b"ACCEPT": True, b"REJECT": False}.get(
            self.call("verify", key + signature + message))

    def sign(self):
        raw = self.call("sign", MANIFEST)
        require(len(raw) == 5261, "invalid signing response")
        return {"public.key": raw[:1952], "manifest.sig": raw[1952:],
                "manifest.txt": MANIFEST, "sample.txt": SAMPLE}


def preflight(providers):
    vectors = receipt.parse(pinned_bytes(ROOT, VECTORS, VECTOR_SHA))
    info, controls = {}, []
    for name, provider in providers.items():
        info[name] = receipt.parse(provider.call("probe"))
        for case in vectors["cases"]:
            key, message, signature = (bytes.fromhex(case[k]) for k in ("pk", "message", "signature"))
            verdict = provider.verify(key, message, signature)
            require(type(verdict) is bool, "invalid vector response")
            actual = "ACCEPT" if verdict else "REJECT"
            controls.append({"provider": name, "source": case["source"], "tcId": case["tcId"],
                             "expected": case["expected"], "observed": actual})
    require(len(controls) == 4 and all(c["observed"] == c["expected"] for c in controls),
            "public vector mismatch")
    require(info["A"]["backend"].startswith("OpenSSL ") and
            info["B"]["backend"] == "PQCLEAN_MLDSA65_CLEAN" and
            info["A"]["native_sha256"] != info["B"]["native_sha256"],
            "unexpected provider configuration")
    return info, controls


def _pins(bundles):
    return {name: digest(files["public.key"]) for name, files in bundles.items()}


def _case(bundles, signer, case):
    other = "B" if signer == "A" else "A"
    files = bundles[other if case == "unexpected-signer" else signer].copy()
    if case == "missing-signature":
        del files["manifest.sig"]
    elif case == "changed-manifest":
        files["manifest.txt"] = b"2" + files["manifest.txt"][1:]
    elif case == "changed-payload":
        files["sample.txt"] += b"\n"
    else:
        require(case in ("original", "unexpected-signer"), "unknown study case")
    return files


def measure(bundles, pins, providers, controls):
    require(set(bundles) == {"A", "B"} and pins == _pins(bundles) and pins["A"] != pins["B"],
            "bundle does not match separate signer pins")
    rows, counts = [], Counter()
    plan = matrix()
    # Do both same-provider controls before either cross-provider direction.
    for direction in ("AA", "BB", "AB", "BA"):
        for expected in plan["rows"]:
            signer, verifier = expected["expected_signer"], expected["verifier"]
            if signer + verifier != direction:
                continue
            files = _case(bundles, signer, expected["case"])
            trace = []
            outcome = glass.evaluate(files, bundles[signer]["public.key"],
                                     providers[verifier], trace=trace)
            observed = {"id": expected["id"], **outcome}
            category = receipt.classify(observed, expected)
            counts[category] += 1
            rows.append({"expected": expected, "observed": observed, "classification": category,
                         "stages": trace, "input_sha256": {k: digest(v) for k, v in files.items()}})
    by_id = {row["expected"]["id"]: row for row in rows}
    require(len(by_id) == len(rows) == 20, "incomplete matrix")
    return {"schema": "pqcr.archive.v1", "study_id": "PQCR-001A",
            "algorithm": "ML-DSA-65", "context_hex": "", "mode": "pure",
            "providers": PROVIDERS, "pins_sha256": pins, "vector_sha256": VECTOR_SHA,
            "controls": controls, "plan_sha256": digest(canonical(plan)),
            "rows": [by_id[row["id"]] for row in plan["rows"]],
            "summary": {"planned": 20, **{key: counts[key] for key in receipt.CATEGORIES}}}


def _write(path, data):
    with path.open("xb") as stream:
        stream.write(data)


def _inventory(directory, names):
    require(not directory.is_symlink() and directory.is_dir() and
            {path.name for path in directory.iterdir()} == set(names), "archive inventory differs")


def load(directory, trust):
    _inventory(directory, ("A", "B", "report.json"))
    require(not trust.resolve().is_relative_to(directory.resolve()), "pins must be external")
    pins = receipt.parse(ledger.read_file(trust))
    bundles = {}
    for label in PROVIDERS:
        folder = directory / label
        _inventory(folder, LENGTHS)
        files = {name: read_public(folder, name, size) for name, size in LENGTHS.items()}
        require(all(len(files[name]) == size for name, size in LENGTHS.items()) and
                files["manifest.txt"] == MANIFEST and files["sample.txt"] == SAMPLE,
                "invalid public fixture")
        bundles[label] = files
    return bundles, pins


def execute(directory, trust=None):
    """Record into a new directory or replay an existing public archive read-only."""
    providers = {label: Provider(label) for label in PROVIDERS}
    recording = trust is None
    if recording:
        require(not directory.resolve().is_relative_to(ROOT / "studies"), "use a separate directory")
        try:
            directory.mkdir()
        except FileExistsError:
            raise CheckError("choose a new study directory") from None
    metadata = {"schema": "pqcr.environment.v1", "python": platform.python_version(),
                "platform": platform.system(), "machine": platform.machine(),
                "sources": {p.name: digest(p.read_bytes()) for p in
                            [WORKER, ROOT / "uv.lock", ROOT / "scripts/pqcr.py",
                             *Path(__file__).parent.glob("*.py")]},
                "calls": {label: provider.calls for label, provider in providers.items()}}
    try:
        info, controls = preflight(providers)
        metadata["providers"] = info
        metadata["vector_controls"] = controls
        if recording:
            bundles = {label: provider.sign() for label, provider in providers.items()}
            pins = _pins(bundles)
            _write(directory / "pins.json", canonical(pins))
            public = directory / "archive"
            public.mkdir()
            for label, files in bundles.items():
                (public / label).mkdir()
                for name, data in files.items():
                    _write(public / label / name, data)
        else:
            public = directory
            bundles, pins = load(public, trust)
        report = measure(bundles, pins, providers, controls)
        data = canonical(report)
        if recording:
            _write(public / "report.json", data)
        else:
            require(ledger.read_file(public / "report.json") == data,
                    "archive replay differs from recorded study")
        metadata["report_sha256"] = digest(data)
        require(report["summary"]["matched"] == 20, "study contains unmatched cases")
        return {"scope": "ML-DSA-65", "controls_matched": len(controls),
                "providers": info, "summary": report["summary"],
                "signature_checks": sum("SIGNATURE" in row["stages"] for row in report["rows"]),
                "report_sha256": digest(data)}
    except NotImplementedError:
        raise CheckError("unsupported provider or version, prepare the archive extra") from None
    except TimeoutError:
        raise CheckError("provider timed out during preparation") from None
    except OSError:
        raise CheckError("archive file or provider operation failed") from None
    finally:
        if recording:
            _write(directory / "environment.json", canonical(metadata))
