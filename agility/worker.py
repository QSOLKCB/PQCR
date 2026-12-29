"""Isolated phase reader and single-use KEM subprocess. Emit public fields only."""
from importlib.metadata import distribution, version
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agility import protocol as p
from kem import worker as kem
from pqcr import archive, cbom, glass, probe, profiles
from pqcr.excavation import pinned_bytes
from pqcr.receipt import canonical, parse
from witness import verify as witness


def identify(phase, algorithm, label):
    expected = p.reference(phase, algorithm, label)
    try:
        package = expected["package"]
        if version(package) != expected["version"]:
            return "IDENTITY_DRIFT"
        if label == "A":
            from cryptography.hazmat.backends.openssl import backend
            from cryptography.hazmat.bindings import _rust as native
            if algorithm == p.KEM:
                from cryptography.hazmat.primitives.asymmetric import mlkem
                if not backend.mlkem_supported():
                    return "UNSUPPORTED"
            else:
                from cryptography.hazmat.primitives.asymmetric import mldsa
            implementation = backend.openssl_version_text()
        elif algorithm == p.KEM:
            from pqcrypto._kem import ml_kem_768 as native
            implementation = "PQCLEAN_MLKEM768_CLEAN"
        else:
            from pqcrypto._sign import ml_dsa_65 as native
            implementation = "PQCLEAN_MLDSA65_CLEAN"
        observed = dict(package=package, version=version(package), backend=implementation,
                        native_sha256=archive.digest(Path(native.__file__).read_bytes()))
        return observed if observed == expected else "IDENTITY_DRIFT"
    except (ImportError, LookupError, NotImplementedError):
        return "UNSUPPORTED"
    except Exception:
        return "PROVIDER_ERROR"


def adapter(label):
    if label == "B":
        return kem.adapter("B")
    from cryptography.hazmat.primitives.asymmetric import mlkem

    def generate():
        key = mlkem.MLKEM768PrivateKey.generate()
        return key.public_key().public_bytes_raw(), key.decapsulate

    def encapsulate(public):
        secret, ciphertext = mlkem.MLKEM768PublicKey.from_public_bytes(public).encapsulate()
        return ciphertext, secret

    return generate, encapsulate


def exchange(phase, receiver, sender, case):
    try:
        for role in dict.fromkeys([receiver, sender]):
            info = identify(phase, p.KEM, role)
            if isinstance(info, str):
                return info
        # Discard even public fingerprints. Only a role outcome leaves this process.
        return kem.exchange(adapter(receiver)[0], adapter(sender)[1], case)[0]
    except (ImportError, NotImplementedError, kem.Unavailable):
        return "UNSUPPORTED"
    except kem.InvalidOutput:
        return "MALFORMED_OUTPUT"
    except Exception:
        return "PROVIDER_ERROR"


def isolated_exchange(phase, row):
    try:
        call = subprocess.run([sys.executable, "-I", "-B", __file__, phase,
                               row["key_generator"], row["encapsulator"], row["case"]],
                              capture_output=True, stdin=subprocess.DEVNULL, env={}, timeout=12)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    except OSError:
        return "WORKER_FAILED"
    if call.returncode:
        return "WORKER_FAILED"
    for code in (*p.ERRORS, "UNSUPPORTED", "AGREED", "DISAGREED", "KEY_LENGTH",
                 "CIPHERTEXT_LENGTH", "FORMAT"):
        if call.stdout == code.encode():
            return code
    return "MALFORMED_OUTPUT"


class Verifier:
    def __init__(self, label):
        self.label = label

    def verify(self, key, message, signature):
        try:
            if self.label == "B":
                from pqcrypto.sign import ml_dsa_65
                return ml_dsa_65.verify(key, message, signature)
            from cryptography.exceptions import InvalidSignature
            from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
            public = MLDSA65PublicKey.from_public_bytes(key)
            try:
                result = public.verify(signature, message, context=b"")
                return True if result is None else None
            except InvalidSignature:
                return False
        except (ImportError, NotImplementedError):
            raise NotImplementedError from None
        except Exception:
            raise OSError from None


def control(verifier, vector):
    try:
        answer = verifier.verify(*(bytes.fromhex(vector[k]) for k in ("pk", "message", "signature")))
        if type(answer) is not bool:
            return "MALFORMED_OUTPUT"
        return "ACCEPT" if answer else "REJECT"
    except NotImplementedError:
        return "UNSUPPORTED"
    except OSError:
        return "PROVIDER_ERROR"


def decision(files, key, verifier):
    result = glass.evaluate(files, key, verifier)
    if result["status"] == "UNSUPPORTED":
        return "UNSUPPORTED"
    if result["status"] == "EXECUTION_ERROR":
        return result["reason"]
    return result["first_failure"] or "ACCEPT"


def measure(files, verifier):
    key = files["public.key"]
    samples = []
    for i in range(p.WARMUP + p.SAMPLES):
        start = perf_counter_ns()
        answer = decision(files, key, verifier)
        elapsed = perf_counter_ns() - start
        if answer != "ACCEPT" or elapsed <= 0:
            code = answer if answer in (*p.ERRORS, "UNSUPPORTED") else "DIFFERENT"
            return dict(status=code, ns=samples)
        if i >= p.WARMUP:
            samples.append(elapsed)
    return dict(status="COMPLETE", ns=samples)


def signatures(registry, providers):
    vectors = parse(pinned_bytes(p.ROOT, archive.VECTORS, archive.VECTOR_SHA))["cases"]
    readers = {k: Verifier(k) for k in "AB"}
    controls = {k: [control(readers[k], v) for v in vectors] if isinstance(providers[k], dict)
                else [] for k in "AB"}
    source = p.ROOT / profiles.SOURCE[profiles.V1][0]
    pins, originals = witness.load_inputs(source / "archive", source / "pins.json")
    rows, timings = [], {}
    for name in p.NAMES:
        profile, bundles = registry[name]
        eligible = True
        for case in profile["evidence"]["cases"]:
            label, signer = case["verifier"], case["expected_signer"]
            stop = p.blocked(providers[label], controls[label])
            if stop:
                pair = [stop, stop]
            else:
                reader = readers[label]
                files = probe.specimen(bundles, name, signer, case["case"])
                key = bundles[signer]["public.key"]
                primary = decision(files, key, reader)
                if name == profiles.V1:
                    separate = witness.specimen(originals, signer, case["case"])
                    pin = pins[signer]
                else:
                    separate, pin = files.copy(), archive.digest(key)
                try:
                    result = witness.evaluate(case, separate, pin, reader.verify)
                    secondary = result["observed"]["first_failure"] or "ACCEPT"
                except witness.Disagreement:
                    secondary = "PROVIDER_ERROR"
                pair = [primary, secondary]
            rows.append(pair)
            eligible &= pair == [case["expected_first_failure"] or "ACCEPT"] * 2
        timings[name] = measure(bundles["A"], readers["A"]) if eligible else None
    return controls, rows, timings


def collect(phase):
    registry, cases = p.corpus()
    providers = {alg: {k: identify(phase, alg, k) for k in "AB"} for alg in (p.DSA, p.KEM)}
    controls, rows, timings = signatures(registry, providers[p.DSA])
    exchanges = [p.kem_block(providers[p.KEM], row) or isolated_exchange(phase, row) for row in cases]
    env = cbom.environment()
    # PQCR-201's snapshot recognises only the original 50.0.0 wheel.
    if any(isinstance(pair["A"], dict) for pair in providers.values()):
        env["metadata_sha256"]["A"] = archive.digest(distribution("cryptography").read_text("METADATA").encode())
    return dict(environment=env, providers=providers, controls=controls,
                archive=rows, timings=timings, kem=exchanges)


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    channel = os.dup(1)
    with open(os.devnull, "wb") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
    phase, *args = sys.argv[1:]
    if phase not in p.PHASES:
        return 2
    data = exchange(phase, *args).encode("ascii") if args else canonical(collect(phase))
    with os.fdopen(channel, "wb") as output:
        output.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
