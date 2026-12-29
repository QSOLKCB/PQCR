"""One disposable ML-KEM-768 case. Never transport a private key or comparison value."""

import hashlib
import hmac
from importlib.metadata import version
import os
import sys


PROVIDERS = {"A": "cryptography 50.0.0 / OpenSSL 4.0.1",
             "B": "pqcrypto 0.3.4 / PQCLEAN_MLKEM768_CLEAN"}
KEY_BYTES, CT_BYTES, SECRET_BYTES = 1184, 1088, 32


class Unavailable(Exception):
    pass


class InvalidOutput(Exception):
    pass


def require_bytes(value, length):
    if type(value) is not bytes or len(value) != length:
        raise InvalidOutput


def adapter(label):
    if label == "A":
        if version("cryptography") != "50.0.0":
            raise Unavailable
        from cryptography.hazmat.backends.openssl import backend
        from cryptography.hazmat.primitives.asymmetric import mlkem

        if (not backend.mlkem_supported()
                or backend.openssl_version_text().split()[:2] != ["OpenSSL", "4.0.1"]):
            raise Unavailable

        def generate():
            private = mlkem.MLKEM768PrivateKey.generate()
            return private.public_key().public_bytes_raw(), private.decapsulate

        def encapsulate(public):
            shared, ciphertext = mlkem.MLKEM768PublicKey.from_public_bytes(public).encapsulate()
            return ciphertext, shared

    elif label == "B":
        if version("pqcrypto") != "0.3.4":
            raise Unavailable
        from pqcrypto.kem import ml_kem_768 as api

        def generate():
            public, private = api.generate_keypair()
            require_bytes(private, 2400)
            return public, lambda ciphertext: api.decrypt(private, ciphertext)

        encapsulate = api.encrypt
    else:
        raise Unavailable
    return generate, encapsulate


def guard(data, size, encoding="raw"):
    if encoding != "raw" or type(data) is not bytes:
        return "FORMAT"
    if len(data) != size:
        return "KEY_LENGTH" if size == KEY_BYTES else "CIPHERTEXT_LENGTH"
    return None


def exchange(generate, encapsulate, case):
    public, decapsulate = generate()
    require_bytes(public, KEY_BYTES)
    # Only deliberately malformed transport inputs can satisfy a guard case.
    encoding = "PEM" if case == "wrong-format" else "raw"
    if case == "short-key":
        public = public[:-1]
    failure = guard(public, KEY_BYTES, encoding)
    if failure:
        return failure, ()

    ciphertext, sent = encapsulate(public)
    require_bytes(ciphertext, CT_BYTES)
    require_bytes(sent, SECRET_BYTES)
    if case == "short-ciphertext":
        ciphertext = ciphertext[:-1]
    failure = guard(ciphertext, CT_BYTES)
    if failure:
        return failure, ()
    if case == "changed-ciphertext":
        ciphertext = bytes([ciphertext[0] ^ 1]) + ciphertext[1:]

    recipient = public
    if case == "wrong-key":
        recipient, decapsulate = generate()
        require_bytes(recipient, KEY_BYTES)
        if recipient == public:
            raise InvalidOutput

    received = decapsulate(ciphertext)
    require_bytes(received, SECRET_BYTES)
    agrees = hmac.compare_digest(sent, received)
    # All private material is immutable bytes or a native object in this process.
    # Do not copy it into a mutable buffer just to wipe that copy.
    return ("AGREED" if agrees else "DISAGREED"), (public, ciphertext, recipient)


def perform(direction, case):
    try:
        if case == "provider-unavailable":
            raise ModuleNotFoundError
        if case == "harness-failure":
            raise RuntimeError
        receiver, sender = direction
        generate, _ = adapter(receiver)
        _, encapsulate = adapter(sender)
    except (Unavailable, ImportError):
        return "UNSUPPORTED", ()
    except Exception:
        return "HARNESS_ERROR", ()
    try:
        return exchange(generate, encapsulate, case)
    except InvalidOutput:
        return "MALFORMED_OUTPUT", ()
    except Exception:
        return "PROVIDER_ERROR", ()


def response(direction, case):
    outcome, public_inputs = perform(direction, case)
    if public_inputs:
        for data, size in zip(public_inputs, (KEY_BYTES, CT_BYTES, KEY_BYTES), strict=True):
            require_bytes(data, size)
    values = [outcome] + [hashlib.sha256(data).hexdigest() for data in public_inputs]
    return " ".join(values).encode("ascii")


def main():
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    # Keep the protocol descriptor separate from Python and native diagnostics.
    channel = os.dup(1)
    with open(os.devnull, "wb") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
    os.write(channel, response(*sys.argv[1:]))
    os.close(channel)


if __name__ == "__main__":
    main()
