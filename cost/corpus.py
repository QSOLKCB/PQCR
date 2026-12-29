"""Fixed, generated public archives. The small workload is the 001A manifest only."""

import hashlib
from pathlib import Path
from dataclasses import dataclass


FIXTURES = Path(__file__).resolve().parent / "fixtures"
SIZES = {"ML-DSA-65": (1952, 3309), "SLH-DSA-SHA2-192s": (48, 16224)}
WORKLOADS = ("small", "medium", "large")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payloads(profile):
    if profile == "small":
        return ()
    if profile == "medium":
        return tuple((f"part-{i:02d}.bin", bytes([i]) * 65536) for i in range(16))
    if profile == "large":
        return (("large.bin", bytes(range(256)) * 32768),)
    raise ValueError("unknown workload")


def manifest(files):
    if not files:
        return b"13ff848cc7c6f51faef679254c9f91fc098b185972c291e74bce675010863f5a  sample.txt\n"
    return "".join(f"{digest(data)}  {name}\n" for name, data in files).encode("ascii")


PINS = {
    "ML-DSA-65.key": "de55fe65f4ddc2aafd344e24b15bb8636b83c447af55ea7098b7365462505d06",
    "ML-DSA-65.large.sig": "f28925971956eca48bdfbc4bf49a0840c6f9c80155ba4a503f9117491a74fd88",
    "ML-DSA-65.medium.sig": "1460c0e94211c8bac08cd9d2df3d6c4d54a2df040669de609035d97d15608ef7",
    "ML-DSA-65.small.sig": "89a3cc22b49f35a9fc2f06eecde4fc893de322457b2d7ada5e179d181f849ba5",
    "SLH-DSA-SHA2-192s.key": "1a93e5eb47877d2f60714338053415fd7b491fa1c81602bcbac038115ed9c932",
    "SLH-DSA-SHA2-192s.large.sig": "88c589a9ac3f6d74924cb7f164278adbdb6b485f8d77030c58141f6eb53ed04d",
    "SLH-DSA-SHA2-192s.medium.sig": "0a4da2121f82bb99a7142b4f3a88134cd909451478645db15a6f2c4ac94b0fea",
    "SLH-DSA-SHA2-192s.small.sig": "50a3c64f57800d50c0b22bda7962cfc20a4e51bcd276618903bc5302f2f4f855",
}


@dataclass(frozen=True)
class Archive:
    algorithm: str
    profile: str
    key: bytes
    signature: bytes
    message: bytes
    files: tuple

    def describe(self):
        return dict(algorithm=self.algorithm, workload=self.profile,
                    public_key_bytes=len(self.key), signature_bytes=len(self.signature),
                    manifest_bytes=len(self.message), payload_bytes=sum(len(b) for _, b in self.files),
                    files=len(self.files), public_key_sha256=digest(self.key),
                    signature_sha256=digest(self.signature), manifest_sha256=digest(self.message))


def load(algorithm, profile, root=FIXTURES):
    if root.is_symlink() or {p.name for p in root.iterdir()} != set(PINS):
        raise ValueError("fixture inventory differs")

    def pinned(name, size):
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
            raise ValueError("invalid fixture")
        data = path.read_bytes()
        if digest(data) != PINS[name]:
            raise ValueError("fixture digest differs")
        return data

    key_size, sig_size = SIZES[algorithm]
    files = payloads(profile)
    return Archive(algorithm, profile, pinned(f"{algorithm}.key", key_size),
                   pinned(f"{algorithm}.{profile}.sig", sig_size), manifest(files), files)
