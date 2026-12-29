"""One isolated ML-DSA-65 operation. Only public bytes cross the pipe."""

import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys


def describe(package, backend, extension):
    native = Path(extension.__file__)
    return json.dumps({
        "package": package, "version": version(package), "backend": backend,
        "native_sha256": hashlib.sha256(native.read_bytes()).hexdigest(),
    }, sort_keys=True).encode()


def openssl(op, data):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.backends.openssl import backend
    from cryptography.hazmat.bindings import _rust
    from cryptography.hazmat.primitives.asymmetric import mldsa

    if op == "probe":
        return describe("cryptography", backend.openssl_version_text(), _rust)
    if op == "sign":
        key = mldsa.MLDSA65PrivateKey.generate()
        return key.public_key().public_bytes_raw() + key.sign(data, context=b"")
    public = mldsa.MLDSA65PublicKey.from_public_bytes(data[:1952])
    try:
        public.verify(data[1952:5261], data[5261:], context=b"")
    except InvalidSignature:
        return b"REJECT"
    return b"ACCEPT"


def pqclean(op, data):
    from pqcrypto._sign import ml_dsa_65 as native
    from pqcrypto.sign import ml_dsa_65 as api

    if op == "probe":
        return describe("pqcrypto", "PQCLEAN_MLDSA65_CLEAN", native)
    if op == "sign":
        public, private = api.generate_keypair()
        return public + api.sign(private, data)
    result = api.verify(data[:1952], data[5261:], data[1952:5261])
    if type(result) is not bool:
        raise ValueError
    return b"ACCEPT" if result else b"REJECT"


def main():
    # A failing native worker must not leave a core file or print a traceback.
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    name, op = sys.argv[1:]
    if op not in ("probe", "sign", "verify"):
        return 4
    package, pinned = {"A": ("cryptography", "50.0.0"), "B": ("pqcrypto", "0.3.4")}[name]
    if version(package) != pinned:
        return 3
    data = sys.stdin.buffer.read(16385)
    if len(data) > 16384 or (op == "verify" and len(data) < 5261):
        return 4
    result = {"A": openssl, "B": pqclean}[name](op, data)
    if op == "sign" and len(result) != 5261:
        return 4
    sys.stdout.buffer.write(result)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ImportError, NotImplementedError):
        sys.exit(3)
    except Exception:
        sys.exit(4)
