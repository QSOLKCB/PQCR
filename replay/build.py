"""Rebuild the fixed PQCR-006 v1 transfer file offline, using public inputs only."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replay"))
from wheels import selected

HISTORY = "evidence/PQCR-001A"
MEMBERS = {
    "LICENSE": "LICENSE", "uv.lock": "uv.lock",
    "OPERATOR.md": "replay/OPERATOR.md", "run.py": "replay/run.py",
    "wheels.py": "replay/wheels.py", "verify.py": "witness/verify.py",
    "protocol.md": "docs/PQCR-001.md", "study.md": "docs/SIGNED_ARCHIVE.md",
    "environment.json": HISTORY + "/environment.json", "pins.json": HISTORY + "/pins.json",
    "archive/report.json": HISTORY + "/archive/report.json",
    "vectors.json": "tests/vectors/ml-dsa-65.json", "NIST-NOTICE.txt": "tests/vectors/NIST-NOTICE.txt",
    **{f"archive/{s}/{n}": f"{HISTORY}/archive/{s}/{n}"
       for s in "AB" for n in ("public.key", "manifest.sig", "sample.txt", "manifest.txt")},
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inputs(root):
    data = {}
    for name, source in MEMBERS.items():
        path = root
        for part in Path(source).parts:
            path /= part
            if path.is_symlink():
                raise ValueError("linked source")
        if not path.is_file() or path.stat().st_size > 131072:
            raise ValueError("invalid source")
        data[name] = path.read_bytes()
    data["requirements.txt"] = "".join(
        f"{file.split('-')[0]}=={file.split('-')[1]} --hash={wheel['hash']}\n"
        for file, wheel in selected(data["uv.lock"])
    ).encode()
    return data


def manifest(data):
    record = dict(schema="pqcr.release.v1", release="PQCR-006-v1",
                  study="PQCR-001A", source_commit="751922dc0d0b46aa0fd2c099eccb590dd9e3fe00",
                  study_commit="ea339b733a2cb925090d6ff7f928b704b4c22bda",
                  members=[dict(path=name, bytes=len(raw), sha256=digest(raw))
                           for name, raw in sorted(data.items())])
    return (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()


def build(root=ROOT):
    data = inputs(root)
    release = manifest(data)
    if release != (root / "evidence/PQCR-006/release.json").read_bytes():
        raise ValueError("release differs")
    data["release.json"] = release
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, raw in sorted(data.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, raw)
    return buffer.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    raw = build()
    with args.destination.open("xb") as stream:
        stream.write(raw)
    print(digest(raw))
