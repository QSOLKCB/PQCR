"""One serial worker per algorithm/workload. Only pinned public inputs are used."""

from dataclasses import replace
import json
from pathlib import Path
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import PINS, digest, load, manifest
from evp import OpenSSL, ProviderError


WARMUP = 10
COUNT = 201
SCOPES = ("signature_ns", "archive_ns")


def archive_check(provider, archive):
    if digest(archive.key) != PINS[archive.algorithm + ".key"]:
        return "KEY_TRUST"
    with provider.key(archive.algorithm, archive.key) as key:
        valid = provider.verify(key, archive.signature, archive.message)
        if type(valid) is not bool:
            raise ProviderError("invalid response")
        if not valid:
            return "SIGNATURE"
    if archive.files and manifest(archive.files) != archive.message:
        return "PAYLOAD_DIGEST"
    return "ACCEPT"


def flipped(raw):
    return bytes([raw[0] ^ 1]) + raw[1:]


def expected(profile):
    outcomes = {"original": "ACCEPT", "changed_manifest": "SIGNATURE",
                "changed_signature": "SIGNATURE", "changed_key": "KEY_TRUST"}
    if profile != "small":
        outcomes["changed_payload"] = "PAYLOAD_DIGEST"
    return outcomes


def controls(provider, archive):
    variants = {"original": archive,
                "changed_manifest": replace(archive, message=flipped(archive.message)),
                "changed_signature": replace(archive, signature=flipped(archive.signature)),
                "changed_key": replace(archive, key=flipped(archive.key))}
    if archive.files:
        name = archive.files[0][0]
        variants["changed_payload"] = replace(archive, files=((name, b""),) + archive.files[1:])
    return {case: archive_check(provider, item) for case, item in variants.items()}


def measure(provider, archive, result):
    result["controls"] = controls(provider, archive)
    if result["controls"] != expected(archive.profile):
        raise ValueError("functional mismatch")
    with provider.key(archive.algorithm, archive.key) as key:
        def signature():
            return provider.verify(key, archive.signature, archive.message)

        def lifecycle():
            return archive_check(provider, archive) == "ACCEPT"

        jobs = list(zip(SCOPES, (signature, lifecycle)))
        for i in range(WARMUP + COUNT):
            for scope, operation in jobs:
                start = perf_counter_ns()
                ok = operation()
                elapsed = perf_counter_ns() - start
                if ok is not True or elapsed <= 0:
                    raise ValueError("invalid timed operation")
                if i >= WARMUP:
                    result[scope].append(elapsed)
            jobs.reverse()


def main():
    algorithm, profile = sys.argv[1:]
    result = dict(algorithm=algorithm, workload=profile, signature_ns=[], archive_ns=[])
    try:
        provider = OpenSSL()
        archive = load(algorithm, profile)
        result.update(openssl=provider.version, inputs=archive.describe())
        measure(provider, archive, result)
        lines = Path("/proc/self/status").read_text().splitlines()
        result["peak_rss_kib"] = int(next(s for s in lines if s.startswith("VmHWM:")).split()[1])
        result["status"] = "COMPLETE"
    except (OSError, ProviderError, ValueError, StopIteration):
        result["status"] = "FAILED"
    print(json.dumps(result))
    return 0 if result["status"] == "COMPLETE" else 1


if __name__ == "__main__":
    sys.exit(main())
