"""Compare raw Ada stdin results to the PQCR-000C grammar boundary offline."""

from collections import Counter
from pathlib import Path
import hashlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pqcr import glass

READER = ROOT / "checked/obj/read_manifest"
SAMPLE = ROOT / "studies/PQCR-001/public/manifest.txt"
SHA256 = "d6c8ec3226b00faa196e718ac2ca67735ba4f568a39e40c725ce7b313459177c"


class PositiveStub:
    def verify(self, key, manifest, signature):
        return True


def cases():
    line = SAMPLE.read_bytes()
    for label, path in [("sample", SAMPLE)] + [
        (s, ROOT / "evidence/PQCR-001A/archive" / s / "manifest.txt") for s in "AB"
    ]:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError(f"fixture drift at {label}")
        yield label, data
    for n in range(258):
        yield f"length-{n}", line[:n].ljust(n, b"x")
    for i in range(77):
        yield f"nul-{i}", line[:i] + b"\0" + line[i + 1:]
    for value in range(256):
        yield f"byte-{value}", bytes([value]) + line[1:]
    yield "other-digest", b"f" * 64 + line[64:]
    yield "uppercase", line.upper()
    yield "crlf", line[:-1] + b"\r\n"
    yield "two-lines", line * 2
    yield "traversal", line[:66] + b"../ple.txt\n"
    yield "utf8-bom", b"\xef\xbb\xbf" + line
    yield "tab", line[:64] + b"\t" + line[65:]


def reference(data):
    files = glass.bundle("A", "original")
    files["manifest.txt"] = data
    row = glass.evaluate(files, glass.PINS["A"], PositiveStub())
    stage = row["first_failure"]
    # A digest mismatch still means the parser reached the digest check.
    if stage in (None, "PAYLOAD_DIGEST"):
        return 0, b"DIGEST_READY " + data[:64] + b"\n"
    if stage in ("FILENAME_POLICY", "MANIFEST_FORMAT"):
        return 1, stage.encode("ascii") + b"\n"
    raise ValueError("unexpected reference stage")


def main():
    counts = Counter()
    for name, data in cases():
        expected = reference(data)
        try:
            proc = subprocess.run([READER], input=data, capture_output=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            counts["execution_error"] += 1
        else:
            if proc.stderr or proc.returncode not in (0, 1):
                counts["execution_error"] += 1
            elif (proc.returncode, proc.stdout) == expected:
                counts[expected[1].split()[0].decode("ascii")] += 1
                continue
            else:
                counts["mismatched"] += 1
        print(f"Failed {name}", file=sys.stderr)
    print("Manifest comparisons", counts.total(), dict(counts))
    return int(bool(counts["execution_error"] or counts["mismatched"]))


if __name__ == "__main__":
    sys.exit(main())
