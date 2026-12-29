"""PQCR-205 Python reference over bounded facts derived from PQCR-202."""
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package

PIN = "0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07"
ROLES = ("ordinary", "profile1", "profile2", "fixture1", "fixture2", "R1a", "R1b", "R2", "R3")
STAGES = ("UNKNOWN_SCHEMA", "MEMBER_COUNT", "NAME_POLICY", "DUPLICATE_PATH",
          "MEMBER_BYTES", "TOTAL_BYTES", "PROFILE_LINK", "HISTORY",
          "MISSING_PARENT", "CORRECTION_CYCLE", "MODEL_PASS")


@dataclass(frozen=True)
class Member:
    name: bytes
    size: int = 0
    role: str = "ordinary"
    owner: int = 0


@dataclass(frozen=True)
class Facts:
    members: tuple[Member, ...]
    parents: tuple[int, ...] = (0, 1, 0, 0)
    schema: str = "pqcr.package.v1"


def release():
    """Check the frozen archive before mapping names and identities to slots."""
    files, manifest = package.load(ROOT / "evidence/PQCR-202/PQCR-202-v1.zip", PIN)
    names = sorted(files)
    roles = {}
    for version in (1, 2):
        path = f"profiles/archive-v{version}.json"
        roles[path] = (f"profile{version}", 0)
        fixtures = json.loads(files[path])["fixtures"]
        for signer, entries in fixtures["sha256"].items():
            for leaf, digest in entries.items():
                name = f"{fixtures['source']}/{signer}/{leaf}"
                package.require(name not in roles and package.digest(files[name]) == digest,
                                "FIXTURE")
                roles[name] = (f"fixture{version}", names.index(path) + 1)

    records = manifest["evidence"]["records"]
    package.require(tuple(row["label"] for row in records) == ROLES[5:], "ORDER")
    ids = [None] + [row["identity"] for row in records]
    for row in records:
        path = f"evidence/PQCR-006/records/{row['identity']}.json"
        package.require(path in files and path not in roles, "RECORD")
        roles[path] = (row["label"], 0)
    members = tuple(Member(name.encode("ascii"), len(files[name]),
                           *roles.get(name, ("ordinary", 0))) for name in names)
    parents = tuple(ids.index(row["corrects"]) for row in records)
    media = Counter(row["media_type"] for row in manifest["members"])
    return Facts(members, parents, manifest["schema"]), dict(media)


def portable(name):
    if not 1 <= len(name) <= 128:
        return False
    for part in name.lower().split(b"/"):
        if not re.fullmatch(rb"[a-z0-9_.-]+", part) or part.endswith(b"."):
            return False
        if re.fullmatch(rb"con|prn|aux|nul|com[1-9]|lpt[1-9]", part.partition(b".")[0]):
            return False
    return True


def admit(facts):
    members = facts.members
    if facts.schema != "pqcr.package.v1":
        return "UNKNOWN_SCHEMA"
    if not 1 <= len(members) <= 80:
        return "MEMBER_COUNT"
    if not all(portable(m.name) for m in members):
        return "NAME_POLICY"
    if len({m.name.lower() for m in members}) != len(members):
        return "DUPLICATE_PATH"
    if max(m.size for m in members) > package.MEMBER_MAX:
        return "MEMBER_BYTES"
    if sum(m.size for m in members) > package.MAX:
        return "TOTAL_BYTES"
    counts = Counter(m.role for m in members)
    for version in (1, 2):
        if counts[f"profile{version}"] != 1 or not counts[f"fixture{version}"]:
            return "PROFILE_LINK"
    owners = {m.role: n for n, m in enumerate(members, 1) if m.role in ROLES[1:3]}
    links = {"fixture1": owners["profile1"], "fixture2": owners["profile2"]}
    for m in members:
        if m.owner != links.get(m.role, 0):
            return "PROFILE_LINK"
    if any(counts[label] != 1 for label in ROLES[5:]):
        return "HISTORY"
    if 5 in facts.parents:
        return "MISSING_PARENT"
    # Reuse the package verifier's visited-set walk on normalised identities.
    try:
        package.corrections([
            dict(identity=str(i), corrects=str(p) if p else None, reason="SETUP" if p else None)
            for i, p in enumerate(facts.parents, 1)])
    except package.Invalid as error:
        return str(error)
    return "MODEL_PASS"
