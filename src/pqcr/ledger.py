"""Content-addressed receipts in a trusted local directory."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .excavation import CheckError
from .receipt import MAX_BYTES, check_id, require, seal, verify

MAX_CHAIN = 64


def read_file(path: Path):
    require(not path.is_symlink() and path.is_file(), "expected regular input file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "input too large")
    return data


def _directory(root):
    require(not root.is_symlink() and root.is_dir(), "expected existing ledger directory")


def _check_history(root, record):
    current = record["attempt"]
    count = 1
    while current["correction"] is not None:
        require(count < MAX_CHAIN, "correction chain exceeds limit")
        previous = _load(root, current["correction"]["parent"])["attempt"]
        require(current["run_id"] == previous["run_id"], "correction belongs to another run")
        require(current["observations"] != previous["observations"], "empty correction")
        current = previous
        count += 1
    return count


def _load(root, identity):
    check_id(identity)
    record = verify(read_file(root / (identity + ".json")))
    require(record["receipt_identity"] == identity, "receipt does not match requested identity")
    return record


def replay(root: Path, identity: str):
    _directory(root)
    record = _load(root, identity)
    count = _check_history(root, record)
    return {"scope": record["scope"], "receipt_identity": identity,
            "chain_length": count, "summary": record["summary"]}


def add(root: Path, raw: bytes):
    """Publish complete bytes in one no-replace operation on a local filesystem."""
    _directory(root)
    data = seal(raw)
    record = verify(data)
    _check_history(root, record)
    identity = record["receipt_identity"]
    target = root / (identity + ".json")
    with NamedTemporaryFile(dir=root) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, target)
        except FileExistsError:
            raise CheckError("receipt path already exists") from None
    return identity
