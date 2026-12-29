"""PQCR-202. Standalone builder and offline verifier for the public evidence snapshot."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile, ZipInfo

HERE = Path(__file__).resolve()
INDEX = "package/SHA256SUMS"
INDEX_SHA = "c4ed2a697a66ac747636ac4b11f98d2e691263e0e26494e8389c95f6c389dee6"
READER = "scripts/package.py"
MANIFEST = "manifest.json"
DOMAIN = b"PQCR/package/v1\x00"
MAX = 1 << 20
MEMBER_MAX = 256 << 10


class Invalid(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def plain(path):
    require(not path.is_symlink() and not any(p.is_symlink() for p in path.parents), "LINK")


def read(path, limit=MEMBER_MAX):
    plain(path)
    require(path.is_file(), "MISSING_OR_SPECIAL")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, "SIZE")
    return data


def inventory(raw):
    # No path from the supplied manifest is ever used for file access.
    require(digest(raw) == INDEX_SHA, "SOURCE_INDEX")
    pins = {}
    for line in raw.decode("ascii").splitlines():
        pin, name = line.split("  ")
        require(all(re.fullmatch("[a-zA-Z0-9_.-]+", s) and s not in (".", "..")
                    for s in name.split("/")), "PATH")
        pins[name] = pin
    pins[INDEX] = INDEX_SHA
    pins[READER] = digest(read(HERE))
    return pins


def collect(root, *, checkout=False):
    plain(root)
    pins = inventory(read(root / INDEX))
    if not checkout:
        children = {}
        for name in {*pins, MANIFEST}:
            for part in Path(name).parents:
                children.setdefault(part, set()).add(Path(name).relative_to(part).parts[0])
        for part, names in children.items():
            folder = root / part
            plain(folder)
            require(folder.is_dir() and {p.name for p in folder.iterdir()} == names, "CLOSURE")
    files = {name: read(root / name) for name in pins}
    if not checkout:
        files[MANIFEST] = read(root / MANIFEST)
    return files


def pack(files):
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return output.getvalue()


def unpack(data):
    # Only accept the exact stored ZIP representation emitted by pack().
    with ZipFile(BytesIO(data)) as archive:
        members = archive.infolist()
        require(len(members) <= 80 and sum(m.file_size for m in members) <= MAX, "ZIP_LIMIT")
        files = {}
        for m in members:
            require(m.filename == m.orig_filename and m.filename not in files and
                    m.external_attr == 0o100644 << 16 and m.flag_bits == m.compress_type == 0 and
                    m.compress_size == m.file_size <= MEMBER_MAX, "ZIP_MEMBER")
            files[m.filename] = archive.read(m)
    require(pack(files) == data, "ZIP_ENCODING")
    return files


def stage(files, folder):
    folder.mkdir()
    for name, data in files.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)


def check_sources(files):
    pins = inventory(files.get(INDEX, b""))
    require(files.keys() == pins.keys(), "CLOSURE")
    for name, data in files.items():
        require(digest(data) == pins[name], "SOURCE_BYTES")
        # Additional tripwires. The fixed public allowlist is the admission boundary.
        require(not re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|PQCR_(SECRET|SHARED_SECRET)_SENTINEL"
                              rb"|github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{30,}", data), "PRIVATE_DATA")


def audit(files):
    # Execute only pinned bytes, in a fresh tree with no import path into the transfer.
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "snapshot"
        stage(files, root)
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", "package/audit.py"],
                              cwd=root, capture_output=True, timeout=90)
        require(proc.returncode == 0, "EMBEDDED_EVIDENCE")
        return json.loads(proc.stdout)


def member(name, data):
    media = {".json": "application/json", ".zip": "application/zip", ".py": "text/x-python",
             ".md": "text/markdown", ".sig": "application/octet-stream",
             ".key": "application/octet-stream"}.get(Path(name).suffix, "text/plain")
    return dict(path=name, bytes=len(data), sha256=digest(data), media_type=media,
                origin="PQCR-202" if name.startswith("package/") or name == READER else "PQCR-201-tree",
                notice="tests/vectors/NIST-NOTICE.txt" if name.startswith("tests/vectors/") else "LICENSE",
                visibility="PUBLIC")


def seal(body):
    return dict(body, package_identity=digest(DOMAIN + encode(body)))


def manifest(files, evidence):
    return seal(dict(schema="pqcr.package.v1", canonicalization="pqcr.jcs-subset.v1",
                     self_hash_exclusion="package_identity", citation="CITATION.cff",
                     provenance=dict(label="DECLARED", repository="QSOLKCB/PQCR",
                                     base="7a1bd83e248b7c7ec8793bdcdf90704a1ea3ef24"),
                     members=[member(k, v) for k, v in sorted(files.items())], evidence=evidence))


def corrections(records):
    require(type(records) is list and len(records) == 4, "HISTORY")
    parents = {}
    for row in records:
        require(type(row) is dict and all(k in row for k in ("identity", "corrects", "reason")),
                "HISTORY")
        identity, parent = row["identity"], row["corrects"]
        require(type(identity) is str and identity not in parents and
                ((parent is None and row["reason"] is None) or
                 (type(parent) is str and row["reason"] in ("SETUP", "RECHECK"))), "HISTORY")
        parents[identity] = parent
    for identity in parents:
        seen = set()
        while identity is not None:
            require(identity in parents, "MISSING_PARENT")
            require(identity not in seen, "CORRECTION_CYCLE")
            seen.add(identity)
            identity = parents[identity]


def verify(files):
    require(MANIFEST in files, "MISSING_MANIFEST")
    payload = {k: v for k, v in files.items() if k != MANIFEST}
    check_sources(payload)
    raw = files[MANIFEST]
    obj = json.loads(raw.decode("utf-8"))
    require(type(obj) is dict and type(obj.get("evidence")) is dict, "MANIFEST")
    corrections(obj["evidence"].get("records"))
    require(encode(manifest(payload, obj["evidence"])) == raw, "MANIFEST")
    require(encode(audit(payload)) == encode(obj["evidence"]), "EVIDENCE_LINKS")
    return obj


def load(path, pin):
    plain(path)
    if path.is_dir():
        files = collect(path)
        require(digest(pack(files)) == pin, "TRANSPORT_PIN")
    else:
        data = read(path, MAX)
        require(digest(data) == pin, "TRANSPORT_PIN")
        files = unpack(data)
    return files, verify(files)


def build(path):
    plain(path)
    source = HERE.parents[1]
    if (source / MANIFEST).exists():
        require(not path.resolve().is_relative_to(source), "NESTED_OUTPUT")
    files = collect(source, checkout=True)
    check_sources(files)
    obj = manifest(files, audit(files))
    files[MANIFEST] = encode(obj)
    data = pack(files)
    pin = digest(data)
    with TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / "candidate.zip"
        candidate.write_bytes(data)
        load(candidate, pin)
        # Same-filesystem publication with no overwrite, even if another builder wins.
        os.link(candidate, path)
    return obj, pin


def assurance(identity, signature, key, fingerprint):
    if signature is None and key is None and fingerprint is None:
        return "NOT_PRESENT"
    if not all((signature, key, fingerprint)):
        return "UNAVAILABLE"
    try:
        public, sig = read(key, 1952), read(signature, 3309)
        if len(public) != 1952 or len(sig) != 3309 or digest(public) != fingerprint:
            return "FAILED"
    except (OSError, Invalid):
        return "FAILED"
    try:
        from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
        from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
    except ImportError:
        return "UNAVAILABLE"
    try:
        MLDSA65PublicKey.from_public_bytes(public).verify(sig, DOMAIN + bytes.fromhex(identity), context=b"")
        return "VERIFIED"
    except (InvalidSignature, ValueError):
        return "FAILED"
    except UnsupportedAlgorithm:
        return "UNAVAILABLE"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("build").add_argument("destination", type=Path)
    check = actions.add_parser("verify")
    check.add_argument("source", type=Path)
    check.add_argument("--sha256", required=True)
    check.add_argument("--restore", type=Path)
    check.add_argument("--signature", type=Path)
    check.add_argument("--key", type=Path)
    check.add_argument("--key-sha256")
    args = parser.parse_args()
    try:
        trust = "NOT_PRESENT"
        if args.action == "build":
            obj, pin = build(args.destination)
        else:
            pin = args.sha256
            files, obj = load(args.source, pin)
            trust = assurance(obj["package_identity"], args.signature, args.key, args.key_sha256)
        ok = trust in ("VERIFIED", "NOT_PRESENT")
        result = dict(status="PACKAGE_VERIFIED", package_identity=obj["package_identity"],
                      zip_sha256=pin, members=len(obj["members"]), assurance=trust,
                      runs=len(obj["evidence"]["runs"]), history=len(obj["evidence"]["records"]))
        if ok and args.action == "verify" and args.restore:
            plain(args.restore)
            require(not args.restore.resolve().is_relative_to(args.source.resolve()), "NESTED_OUTPUT")
            stage(files, args.restore)
        print(json.dumps(result, indent=2))
        return 0 if ok else 1
    except (OSError, ValueError, BadZipFile, subprocess.SubprocessError,
            RuntimeError, OverflowError) as exc:
        print(json.dumps(dict(status="PACKAGE_FAILED", reason=str(exc) if isinstance(exc, Invalid)
                              else "INPUT_OR_RUNTIME")))
        return 2


if __name__ == "__main__":
    sys.exit(main())
