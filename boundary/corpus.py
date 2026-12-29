"""Deterministic admission facts with expectations independent of the two readers."""
from dataclasses import replace
from itertools import product
from string import ascii_letters, digits

from boundary.policy import Facts, Member, ROLES

PASS = "MODEL_PASS"
BASE = Facts(tuple(Member(role.encode(), 1, role, {"fixture1": 1, "fixture2": 2}.get(role, 0))
                   for role in ROLES[1:]) + (Member(b"x"),))


def change(facts, index, **values):
    files = list(facts.members)
    files[index] = replace(files[index], **values)
    return replace(facts, members=tuple(files))


def forest(parents):
    # Remove roots, then their children. Any remaining nodes depend on a cycle.
    reached = {0}
    for _ in range(4):
        reached.update([i for i, parent in enumerate(parents, 1) if parent in reached])
    return len(reached) == 5


def cases(release):
    yield "release", release, PASS
    for index, member in enumerate(release.members):
        for label, values, stage in (
                ("traversal", dict(name=b"../bad"), "NAME_POLICY"),
                ("oversize", dict(size=262145), "MEMBER_BYTES"),
                ("owner", dict(owner=81), "PROFILE_LINK"),
                ("empty", dict(size=0), PASS)):
            yield f"{label}-{index}", change(release, index, **values), stage
        duplicate = replace(member, name=member.name.swapcase())
        yield f"alias-{index}", Facts(release.members + (duplicate,)), "DUPLICATE_PATH"

    yield "exact-duplicate", Facts(BASE.members + (BASE.members[-1],)), "DUPLICATE_PATH"
    yield "last-slot-owner", change(BASE, 3, owner=80), "PROFILE_LINK"

    for parents in product(range(5), repeat=4):
        stage = PASS if forest(parents) else "CORRECTION_CYCLE"
        yield "graph-" + "".join(map(str, parents)), Facts(BASE.members, parents), stage
    for i in range(4):
        parents = [0] * 4
        parents[i] = 5
        yield f"missing-{i}", Facts(BASE.members, tuple(parents)), "MISSING_PARENT"
    yield "dangling-cycle", Facts(BASE.members, (1, 0, 0, 5)), "MISSING_PARENT"

    for i in range(256):
        valid = chr(i) in ascii_letters + digits + "._-/"
        yield f"octet-{i}", change(BASE, -1, name=bytes((120, i, 121))), PASS if valid else "NAME_POLICY"
    for n in range(130):
        stage = PASS if 1 <= n <= 128 else "NAME_POLICY"
        yield f"length-{n}", change(BASE, -1, name=b"z" * n), stage
    for i, name in enumerate((b"/abs", b"a//b", b"dir/", b".", b"..", b"./a", b"a/../b",
                              b"x/./z", b"a./b", b"bad.", b"C:/x", b"a\\b", b"Nul.txt",
                              b"PrN", b"x/CoN/y", b"aUX", b"COM1.txt", b"lpt9", b"abc/COM8")):
        yield f"path-{i}", change(BASE, -1, name=name), "NAME_POLICY"
    for i, name in enumerate((b".file", b"..ok", b"auxiliary", b"com0", b"lpt10", b"con-file")):
        yield f"portable-{i}", change(BASE, -1, name=name), PASS
    for i, schema in enumerate(("", "pqcr.package.v2", "PQCR.package.v1", "pqcr.package.v1 ")):
        yield f"schema-{i}", replace(BASE, schema=schema), "UNKNOWN_SCHEMA"

    extended = BASE.members + tuple(Member(f"extra{i}".encode()) for i in range(72))
    for n in range(82):
        stage = ("MEMBER_COUNT" if n in (0, 81) else "PROFILE_LINK" if n < 4
                 else "HISTORY" if n < 8 else PASS)
        if n == 9:
            continue  # Already included in the exhaustive graph series.
        yield f"count-{n}", Facts(extended[:n]), stage
    for i in range(8):
        stage = "PROFILE_LINK" if i < 4 else "HISTORY"
        yield f"absent-{i}", change(BASE, i, role="ordinary", owner=0), stage
        if i not in (2, 3):
            yield f"extra-{i}", change(BASE, -1, role=ROLES[i + 1]), stage
    for i in (2, 3):
        for owner in (0, 4 - i, 9, 81):
            yield f"fixture-{i}-{owner}", change(BASE, i, owner=owner), "PROFILE_LINK"
    for size in (262143, 262144, 262145):
        stage = PASS if size <= 262144 else "MEMBER_BYTES"
        yield f"member-{size}", change(BASE, -1, size=size), stage
    for total in (1048575, 1048576, 1048577):
        files = tuple(replace(m, size=262144 if i < 3 else total - 3 * 262144 - 4 if i == 3 else m.size)
                      for i, m in enumerate(BASE.members))
        yield f"total-{total}", Facts(files), PASS if total <= 1048576 else "TOTAL_BYTES"

    # Add faults cumulatively, from the last gate back to the first.
    bad = Facts(BASE.members, (1, 5, 0, 0))
    bad = change(bad, 5, role="ordinary")
    yield "precedence-history", bad, "HISTORY"
    bad = change(bad, 2, owner=0)
    yield "precedence-profile", bad, "PROFILE_LINK"
    bad = replace(bad, members=tuple(replace(m, size=262144) for m in bad.members))
    yield "precedence-total", bad, "TOTAL_BYTES"
    bad = change(bad, 0, size=262145)
    yield "precedence-member", bad, "MEMBER_BYTES"
    bad = change(bad, 1, name=bad.members[0].name)
    yield "precedence-duplicate", bad, "DUPLICATE_PATH"
    bad = change(bad, -1, name=b"..")
    yield "precedence-name", bad, "NAME_POLICY"
    bad = replace(bad, members=bad.members + extended[9:])
    yield "precedence-count", bad, "MEMBER_COUNT"
    yield "precedence-schema", replace(bad, schema="v0"), "UNKNOWN_SCHEMA"
