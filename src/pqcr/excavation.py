"""Read-only, bounded checks for the pinned PQCR-000A inputs."""

import hashlib
import json
from pathlib import Path
import re

PLAN = "docs/archive/PQCR_ADVANCED_PLAN.md"
PLAN_SHA256 = "b45b0bd3af4a3e879e12d07a8c3cfcb70d33cae92347327c9753471416f7a271"
REGISTER = "docs/donors.json"
REGISTER_SHA256 = "fb32742bdacb0604073387465b13c3ab4805ca30c12ec1fc61f088a9c6112aba"
SAMPLE_DIR = "studies/PQCR-001/public"
SAMPLE = b"PQCR sample 01\n"
MANIFEST = hashlib.sha256(SAMPLE).hexdigest().encode("ascii") + b"  sample.txt\n"
DONORS = ("QEC", "QEC-ADA", "INVARIANT", "OPT", "PROVENANCE")


class CheckError(ValueError):
    """A public check failed. Avoid quoting input bytes in diagnostics."""


def local_path(root: Path, name: str) -> Path:
    path = root
    for part in name.split("/"):
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", part) or part in {".", ".."}:
            raise CheckError("invalid inventory path")
        path = path / part
        if path.is_symlink():
            raise CheckError(f"link in inventory path: {name}")
    return path


def read_public(root: Path, name: str, limit: int) -> bytes:
    path = local_path(root, name)
    if not path.is_file():
        raise CheckError(f"missing or irregular file: {name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise CheckError(f"file exceeds limit: {name}")
    return data


def pinned_bytes(root: Path, name: str, digest: str) -> bytes:
    data = read_public(root, name, 1 << 20)
    if hashlib.sha256(data).hexdigest() != digest:
        raise CheckError(f"SHA-256 mismatch: {name}")
    return data


def register(root: Path) -> dict:
    plan = pinned_bytes(root, PLAN, PLAN_SHA256).decode("utf-8")
    # The digest fixes the entire v1 register before any path is consumed.
    data = json.loads(pinned_bytes(root, REGISTER, REGISTER_SHA256))
    if data["schema"] != "pqcr.donors.v1":
        raise CheckError("unknown donor schema")
    records = data["donors"]
    if [d["repository"] for d in records] != [f"QSOLKCB/{name}" for name in DONORS]:
        raise CheckError("donor list differs")
    for donor in records:
        ref = f"https://github.com/{donor['repository']}/tree/{donor['commit']}"
        if ref not in plan or "LICENSE" not in donor["files"]:
            raise CheckError("missing source reference or licence")
    return data


def check_source(root: Path, donor: dict) -> int:
    """Check selected bytes from a local directory. Never import donor code."""
    for name, digest in donor["files"].items():
        pinned_bytes(root, name, digest)
    return len(donor["files"])


def check_sample(root: Path) -> None:
    # This mission accepts only two exact public byte strings. No general
    # archive reader or heuristic scanner is needed for this closed set.
    fixtures = {"sample.txt": SAMPLE, "manifest.txt": MANIFEST}
    for parent, allowed in (
        ("studies", {"PQCR-001"}),
        ("studies/PQCR-001", {"public"}),
        (SAMPLE_DIR, set(fixtures)),
    ):
        directory = local_path(root, parent)
        if {entry.name for entry in directory.iterdir()} != allowed:
            raise CheckError(f"unexpected or missing inventory entry under {parent}")
    for filename, expected in fixtures.items():
        name = f"{SAMPLE_DIR}/{filename}"
        if read_public(root, name, len(expected)) != expected:
            raise CheckError(f"unexpected public bytes: {name}")
