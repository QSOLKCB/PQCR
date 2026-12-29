"""PQCR-201. Offline, profile-bound research inventory and run receipts."""
from collections import Counter
from itertools import combinations
from importlib import metadata
import locale
from pathlib import Path
import platform
import re
import sys
import tomllib
from uuid import uuid4

from . import glass, probe, profiles
from .archive import digest
from .excavation import CheckError, pinned_bytes, read_public
from .receipt import CATEGORIES, canonical, check_id, classify, parse, require

ROOT = profiles.ROOT
FORMAT = profiles.FORMAT
LOCK = "1f4af3a3d21c2575b62a8fcb1e6fb385960e78a41f43da1d197cc2a205a19059"
PRIOR = "36ac6f5a2ca5001cf21fedbff8a2795a8351eff1"
HISTORY = {
    "import-probe": "0465f225a434cda2fc2bf8cc665846fad74d4d504bf09b3a03270601748fe044",
    "admission": profiles.ADMISSION,
    "partial": "e2a2593a3eea06e0b53f231100eecb6481f8b466b3db6c5bc0834467d0d0d677",
}
SOURCES = ("scripts/provider.py", "scripts/profiles.py", "src/pqcr/archive.py",
           "src/pqcr/profiles.py", "src/pqcr/probe.py", "src/pqcr/glass.py",
           "src/pqcr/receipt.py", "src/pqcr/plan.py", "src/pqcr/excavation.py",
           "src/pqcr/ledger.py", "src/pqcr/cbom.py")
BACKENDS = {"A": ("cryptography", "50.0.0", "OpenSSL"), "B": ("pqcrypto", "0.3.4", "PQClean")}


def sha(obj):
    return digest(canonical(obj))


def graph(nodes):
    """Keep shared code lineage separate from observed binary equality."""
    edges = []
    for a, b in combinations(sorted(nodes), 2):
        x, y = nodes[a], nodes[b]
        if not x["native_sha256"] or not y["native_sha256"]:
            relation = "UNRESOLVED"
        elif x["native_sha256"] == y["native_sha256"]:
            relation = "SAME_NATIVE_BYTES"
        elif x["family"] == y["family"]:
            relation = "SHARED_FAMILY"
        else:
            relation = "DISTINCT_REPORTED_FAMILIES"
        edges.append(dict(left=a, right=b, relation=relation))
    return dict(nodes=nodes, edges=edges)


def synthetic():
    # Two interfaces over one simulated module and another build of that family.
    nodes = {role: dict(front_end=role, family="OpenSSL", native_sha256=digest(token))
             for role, token in [("binding", b"fixture-one"), ("cli", b"fixture-one"),
                                 ("other-build", b"fixture-two")]}
    return dict(schema="pqcr.cbom.v1", canonicalization=FORMAT, scope="SYNTHETIC",
                run_id="shared-openssl", declared=dict(interfaces=nodes), observed={},
                derived=dict(graph=graph(nodes)), unresolved=["live_implementation"])


# Reference wheels from the PQCR-006 Linux x86-64 CPython 3.12 preparation lane.
WHEEL_TAGS = {
    "cffi": "cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64",
    "cryptography": "cp311-abi3-manylinux_2_34_x86_64",
    "pqcrypto": "cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64",
    "pycparser": "py3-none-any",
}


def dependencies():
    lock = tomllib.loads(pinned_bytes(ROOT, "uv.lock", LOCK).decode())
    packages = {}
    for pkg in lock["package"]:
        if pkg["name"] == "pqcr":
            continue
        filename = f"{pkg['name']}-{pkg['version']}-{WHEEL_TAGS[pkg['name']]}.whl"
        wheel, = [w for w in pkg["wheels"] if w["url"].endswith("/" + filename)]
        packages[pkg["name"]] = dict(
            version=pkg["version"], sdist_sha256=pkg["sdist"]["hash"][7:] if "sdist" in pkg else None,
            reference_wheel=filename, reference_sha256=wheel["hash"][7:],
            requires=sorted(d["name"] for d in pkg.get("dependencies", [])))
    return dict(lock_sha256=LOCK, packages=packages)


def environment():
    """Collect bounded public fields only. Never serialize paths, hostnames or env vars."""
    cpu = {}
    try:
        with Path("/proc/cpuinfo").open("rb") as stream:
            for line in stream.read(4096).split(b"\n\n")[0].splitlines():
                key, _, value = line.partition(b":")
                if key.strip() in (b"cpu family", b"model", b"stepping") and value.strip().isdigit():
                    cpu[key.strip().decode()] = int(value)
    except OSError:
        pass
    package_metadata = {}
    for role, (package, version, _) in BACKENDS.items():
        package_metadata[role] = None
        try:
            dist = metadata.distribution(package)
            content = dist.read_text("METADATA")
            if content and dist.version == version:
                package_metadata[role] = digest(content.encode())
        except (OSError, metadata.PackageNotFoundError, UnicodeError):
            pass
    release = re.match(r"[0-9.]+", platform.release())
    return dict(system=platform.system(), release=release[0] if release else None,
                machine=platform.machine(), metadata_sha256=package_metadata,
                runtime=platform.python_implementation(), python=platform.python_version(),
                locale_encoding=locale.getencoding(), isolated=sys.flags.isolated, cpu=cpu or None)


def validate_environment(env):
    names = {"system", "machine", "runtime", "python", "locale_encoding"}
    require(type(env) is dict and env.keys() == names | {"cpu", "isolated", "release", "metadata_sha256"}, "environment fields")
    for key in names:
        require(type(env[key]) is str and re.fullmatch(r"[A-Za-z0-9_.+~-]{1,96}", env[key]),
                "invalid environment value")
    require(env["release"] is None or (type(env["release"]) is str and
            re.fullmatch(r"[0-9.]{1,40}", env["release"])), "invalid release")
    packages = env["metadata_sha256"]
    require(type(packages) is dict and packages.keys() == BACKENDS.keys(), "package coverage")
    for value in packages.values():
        if value is not None:
            check_id(value)
    cpu = env["cpu"]
    require(env["isolated"] in (0, 1) and (cpu is None or
            (type(cpu) is dict and cpu and cpu.keys() <= {"cpu family", "model", "stepping"}
             and all(type(v) is int for v in cpu.values()))), "invalid runtime facts")


def validate_capability(role, entry):
    require(type(entry) is dict and type(entry.get("controls")) is list, "bad capability")
    state = entry.get("status")
    checks = entry["controls"]
    reference = (("sigGen", 45, "ACCEPT"), ("sigVer", 40, "REJECT"))
    for check, (source, case, verdict) in zip(checks, reference):
        require(type(check) is dict and check.get("observed") in ("ACCEPT", "REJECT") and
                check == dict(source=source, tcId=case, expected=verdict, observed=check["observed"]),
                "invalid vector control")
    if state in ("UNSUPPORTED", "EXECUTION_ERROR"):
        require(set(entry) == {"status", "controls"} and len(checks) < 2, "invalid unavailable probe")
        return
    require(set(entry) == {"status", "controls", "observed"} and len(checks) == 2,
            "missing probe controls")
    passed = all(c["expected"] == c["observed"] for c in checks)
    require(state == ("MATCH" if passed else "CONTROL_FAILURE"), "incorrect capability verdict")
    info = entry["observed"]
    require(type(info) is dict and set(info) == {"package", "version", "backend", "native_sha256"},
            "invalid build fields")
    check_id(info["native_sha256"])
    backend = info["backend"]
    require((info["package"], info["version"]) == BACKENDS[role][:2] and
            type(backend) is str and (re.fullmatch(r"OpenSSL [0-9a-zA-Z.+-]{1,32}( [0-9]{1,2} [A-Za-z]{3} [0-9]{4})?", backend)
            if role == "A" else backend == "PQCLEAN_MLDSA65_CLEAN"), "unexpected provider build")


class RecordedAnswer:
    """Replay public stage decisions only, without invoking a native implementation."""

    def __init__(self, row):
        self.row = row

    def verify(self, *args):
        reason = self.row.get("reason")
        if reason == "CAPABILITY_MISSING":
            raise NotImplementedError
        if reason == "TIMEOUT":
            raise TimeoutError
        if reason == "PROVIDER_ERROR":
            raise OSError
        if reason == "MALFORMED_OUTPUT":
            return None
        return self.row.get("first_failure") != "SIGNATURE"


def validate_observation(profile, bundles, obs):
    require(type(obs) is dict and type(obs.get("providers")) is dict and
            set(obs["providers"]) == set(BACKENDS), "provider coverage")
    for role, entry in obs["providers"].items():
        validate_capability(role, entry)
    plan = profile["evidence"]["cases"]
    require(type(obs.get("rows")) is list and len(obs["rows"]) == len(plan), "case coverage")
    counts = Counter()
    for row, case in zip(obs["rows"], plan):
        require(type(row) is dict, "invalid case")
        state = obs["providers"][case["verifier"]]["status"]
        if state == "MATCH":
            signer = case["expected_signer"]
            files = probe.specimen(bundles, profile["profile_id"], signer, case["case"])
            outcome = glass.evaluate(files, bundles[signer]["public.key"], RecordedAnswer(row))
        elif state == "UNSUPPORTED":
            outcome = dict(status=state, reason="CAPABILITY_MISSING")
        elif state == "EXECUTION_ERROR":
            outcome = dict(status=state, reason="PROVIDER_ERROR")
        else:
            outcome = dict(status="UNEXECUTED", reason="NOT_RUN")
        result = dict(id=case["id"], **outcome)
        category = classify(result, case)
        require(row == dict(result, classification=category), "inconsistent case")
        counts[category] += 1
    totals = dict(planned=len(plan), **{k: counts[k] for k in CATEGORIES})
    status = "MATCH" if counts["matched"] == len(plan) else "INCOMPLETE_OR_DIFFERENT"
    require(obs == dict(schema="pqcr.probe.v1", canonicalization=FORMAT,
                        profile_id=profile["profile_id"], profile_identity=profile["profile_identity"],
                        rows=obs["rows"], providers=obs["providers"], status=status, summary=totals),
            "inconsistent observation")


def build(entry, obs, run_id, env, *, historical=False):
    profile, bundles = entry
    validate_observation(profile, bundles, obs)
    if historical:
        require(run_id in HISTORY and env is None and sha(obs) == HISTORY[run_id], "unknown prior run")
        source = dict(commit=PRIOR, probe_sha256="68a5d620195d9ac8c01e334ad5916242aafb10853b4a1f4f480def8bc586a3fb",
                      adapter_sha256="df2798e081bbca0b25a6016b12fed740837281ffa51131dad39c04a23a4d5ae8")
    else:
        require(type(run_id) is str and re.fullmatch("[0-9a-f]{32}", run_id), "invalid run ID")
        validate_environment(env)
        files = {name: digest(read_public(ROOT, name, 1 << 20)) for name in SOURCES}
        source = dict(files=files, inventory_sha256=sha(files))
    gaps = ["compiler_flags", "installed_wheel_identity", "indirect_native_dependencies",
            "system_library_mapping", "network_isolation", "pqcrypto.sdist"]
    if env is None:
        gaps.append("runtime_environment")
    else:
        gaps.extend(k for k in ("cpu", "release") if env[k] is None)
        gaps.extend(k + ".metadata" for k, value in env["metadata_sha256"].items() if value is None)
    nodes = {}
    for role, capability in obs["providers"].items():
        info = capability.get("observed")
        if info is None:
            gaps.append(role + ".implementation")
        nodes[role] = dict(front_end=BACKENDS[role][0], family=BACKENDS[role][2] if info else None,
                           native_sha256=info["native_sha256"] if info else None)
    declared = dict(profile_id=profile["profile_id"], profile_revision=profile["profile_revision"],
                    profile_identity=profile["profile_identity"], profile_sha256=sha(profile),
                    cryptography=profile["cryptography"], capability=profile["capability"],
                    vector_sha256=profile["fixtures"]["vector_sha256"], dependencies=dependencies(),
                    source=source)
    bill = dict(schema="pqcr.cbom.v1", canonicalization=FORMAT, run_id=run_id,
                scope="RETAINED" if historical else "LIVE", declared=declared,
                observed=dict(environment=env, providers=obs["providers"]),
                derived=dict(graph=graph(nodes)), unresolved=gaps)
    receipt = dict(schema="pqcr.run-receipt.v1", canonicalization=FORMAT, run_id=run_id,
                   profile_identity=profile["profile_identity"], cbom_sha256=sha(bill),
                   observation_sha256=sha(obs), status=obs["status"])
    receipt["receipt_identity"] = digest(b"PQCR/run-receipt/v1\x00" + canonical(receipt))
    run = dict(schema="pqcr.run.v1", canonicalization=FORMAT, cbom=bill, receipt=receipt,
               profile_id=profile["profile_id"], status=obs["status"], summary=obs["summary"])
    if not historical:
        run["observation"] = obs
    return run


def live(entry):
    run_id = uuid4().hex
    env = environment()
    return build(entry, probe.run(*entry), run_id, env)


def retained(records, name):
    raw = pinned_bytes(ROOT, f"evidence/PQCR-200/{name}.json", HISTORY[name])
    obs = parse(raw)
    return build(records[obs["profile_id"]], obs, name, None, historical=True)


def verify(raw, records):
    obj = parse(raw)
    try:
        name = obj["profile_id"]
        bill = obj["cbom"]
        expected = build(records[name], obj["observation"], bill["run_id"],
                         bill["observed"]["environment"])
        require(canonical(expected) == raw, "CBOM, receipt or encoding differs")
        return expected
    except (KeyError, TypeError):
        raise CheckError("invalid live run") from None
