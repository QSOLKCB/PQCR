"""Fresh process per verifier. Return only public observations and native identities."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from history import ROOT, load
from pqcr import archive
from pqcr.excavation import CheckError
from pqcr.receipt import canonical, parse

sys.path.insert(0, str(ROOT / "cost"))
from evp import OpenSSL, ProviderError


class SystemVerifier:
    def __init__(self):
        self.evp = OpenSSL()
        version = self.evp.version.split()[1]
        if not version.startswith("3.5."):
            raise NotImplementedError
        # Bind the actual mapped library, independent of the openssl CLI on PATH.
        paths = {line.split()[-1] for line in Path("/proc/self/maps").read_text().splitlines()
                 if line.endswith("/libcrypto.so.3")}
        if len(paths) != 1:
            raise OSError
        self.info = dict(package="libcrypto.so.3", version=version, backend="OpenSSL default",
                         native_sha256=archive.digest(Path(paths.pop()).read_bytes()))

    def verify(self, key, message, signature):
        with self.evp.key("ML-DSA-65", key) as public:
            return self.evp.verify(public, signature, message)


def decision(provider, key, message, signature):
    try:
        result = provider.verify(key, message, signature)
    except NotImplementedError:
        return "UNSUPPORTED"
    except TimeoutError:
        return "TIMEOUT"
    except (ProviderError, OSError, CheckError):
        return "PROVIDER_ERROR"
    if type(result) is not bool:
        return "MALFORMED_OUTPUT"
    return "ACCEPT" if result else "REJECT"


def collect(label):
    registry, inputs, vectors = load()
    try:
        if label == "C":
            provider = SystemVerifier()
            info = provider.info
        else:
            provider = archive.Provider(label)
            info = parse(provider.call("probe"))
    except NotImplementedError:
        return {"error": "UNSUPPORTED"}
    except (OSError, AttributeError, CheckError):
        return {"error": "PROBE_FAILED"}

    checks = [decision(provider, *(bytes.fromhex(v[k]) for k in ("pk", "message", "signature")))
              for v in vectors]
    signatures = {}
    for item in registry["fixtures"]:
        if item["signature_check"]:
            files = inputs[item["id"]]
            signatures[item["id"]] = decision(provider, files["public.key"],
                                               files["manifest.txt"], files["manifest.sig"])
    return dict(provider=info, controls=checks, signatures=signatures)


if __name__ == "__main__":
    sys.stdout.buffer.write(canonical(collect(sys.argv[1])))
