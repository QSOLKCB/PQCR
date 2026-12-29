"""Trusted PQCR-204 live bridge. The coordinator first verifies and restores PQCR-202."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "kem"), str(Path.cwd() / "src")]
from pqcr import archive, cbom, probe, profiles
from pqcr.receipt import canonical
import study as kem


def identify(role):
    try:
        kem.worker.adapter(role)
        if role == "A":
            from cryptography.hazmat.bindings import _rust as native
            from cryptography.hazmat.backends.openssl import backend
            name = backend.openssl_version_text()
        else:
            from pqcrypto._kem import ml_kem_768 as native
            name = "PQCLEAN_MLKEM768_CLEAN"
        package, version, _ = cbom.BACKENDS[role]
        return dict(package=package, version=version, backend=name,
                    native_sha256=archive.digest(Path(native.__file__).read_bytes()))
    except (ImportError, NotImplementedError, kem.worker.Unavailable):
        return "UNSUPPORTED"
    except Exception:
        return "PROVIDER_ERROR"


def exchanges():
    providers = {role: identify(role) for role in "AB"}
    results = []
    for direction in kem.DIRECTIONS:
        statuses = [providers[k] for k in direction]
        for case in kem.CASES:
            if "PROVIDER_ERROR" in statuses:
                outcome = "PROVIDER_ERROR"
            elif "UNSUPPORTED" in statuses:
                outcome = "UNSUPPORTED"
            else:
                # One disposable child per case. Retain only the closed outcome vocabulary.
                outcome = kem.invoke(direction, case)["outcome"]
            results.append(outcome)
    return dict(providers=providers, outcomes=results)


def main():
    name, = sys.argv[1:]
    if name == "ML-KEM-768":
        observation = exchanges()
    else:
        records = profiles.registry(Path.cwd() / "profiles")
        observation = probe.run(*records[name])
    sys.stdout.buffer.write(canonical(dict(environment=cbom.environment(), observation=observation)))


if __name__ == "__main__":
    main()
