"""PQCR-204. Offline comparison of a fixed transfer with a separately prepared platform."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
import package as pkg
from package import digest, encode, require

PIN = "0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07"
IDENTITY = "69a7f3bb3e7587ba49703d126d8018fd477c0654ac2c32a74b62488bf71c247d"
ZIP = ROOT / "evidence/PQCR-202/PQCR-202-v1.zip"
BASE = "9778969f97924af7d914354340e28fa349761d8907a56e490aa57693f1852128"
TOOLS = {
    "scripts/package.py": "f09c280328484fa46d002a25a50ce6457da92da5ad5606fdcb5ad850af48128b",
    "kem/study.py": "5944d54235d9d366f9fd231cedc065d9d4162bd36585dce6f74da0ec923940b7",
    "kem/worker.py": "fe1d31b38205d2f9ebb226231b5d8ac26c67b23543e43baaf586ae8548b72ad5",
    "terrain/aarch64.txt": "4a692d79dbce6d9c98639b82955c00f4ad48c02c9f2be2095c983e588c75c2ff",
    "terrain/x86_64.txt": "12532594461e68005f39e11e9c789e925b081f9e62a701decf648e1eb7b369eb",
}
TARGET = dict(system="Linux", os="ubuntu", version="24.04", machine="aarch64")
KEM = "ML-KEM-768"
PROFILES = ("archive-v1", "archive-v2", KEM)
BLOCKED = ("NOT_PREPARED", "INTERPRETER_UNAVAILABLE")
FAILURES = ("TIMEOUT", "WORKER_FAILED", "MALFORMED_OUTPUT", "PROVIDER_ERROR", "HARNESS_ERROR")
MATCH, DIFFERENT = "SUPPORTED_AND_MATCHED", "SUPPORTED_BUT_DIFFERENT"
UNSUPPORTED, FAILED, UNKNOWN = "EXPLICITLY_UNSUPPORTED", "EXECUTION_FAILED", "UNRESOLVED"
CATEGORIES = (MATCH, DIFFERENT, UNSUPPORTED, FAILED, UNKNOWN)
INVALID = (ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError)


def pinned(name, pin):
    data = pkg.read(ROOT / name)
    require(digest(data) == pin, "SOURCE_DRIFT")
    return data


def operator():
    os_info = platform.freedesktop_os_release()
    return dict(system=platform.system(), os=os_info["ID"], version=os_info["VERSION_ID"],
                machine=platform.machine(), python=platform.python_version())


def terrain(host):
    require(host.keys() == TARGET.keys() | {"python"} and all(
        type(v) is str and re.fullmatch(r"[a-zA-Z0-9._-]{1,48}", v) for v in host.values()), "HOST")
    if all(host[k] == v for k, v in TARGET.items()):
        return "TARGET"
    if host["system"] == "Linux" and host["machine"] == "x86_64":
        return "CONTROL"
    return "OTHER"


def prepare(incoming, destination):
    for name, pin in TOOLS.items():
        pinned(name, pin)
    reference = json.loads(pinned("evidence/PQCR-203/update.json", BASE))
    files, obj = pkg.load(incoming, PIN)
    require(obj["package_identity"] == IDENTITY, "PACKAGE_IDENTITY")
    pkg.stage(files, destination)
    restored, confirmed = pkg.load(destination, PIN)
    require(confirmed == obj and restored == files, "RESTORE_DRIFT")
    inventory = dict(status="PACKAGE_VERIFIED", zip_sha256=PIN, package_identity=IDENTITY,
                     members=len(obj["members"]), evidence_sha256=digest(encode(obj["evidence"])),
                     history=obj["evidence"]["records"], runs=len(obj["evidence"]["runs"]),
                     report_sha256=obj["evidence"]["report_sha256"], assurance="NOT_PRESENT")
    return inventory, reference


def replay(root, registry, reference):
    """Replay saved signature decisions through the frozen protocol, without providers."""
    from pqcr import cbom, glass, probe
    from pqcr.receipt import canonical, classify, parse
    summary = {}
    for name, source in zip(PROFILES[:2], ("import-probe", "admission")):
        profile, bundles = registry[name]
        saved = parse(pkg.read(root / f"evidence/PQCR-200/{source}.json"))
        cbom.validate_observation(profile, bundles, saved)
        rows = []
        for case, recorded in zip(profile["evidence"]["cases"], saved["rows"], strict=True):
            signer = case["expected_signer"]
            files = probe.specimen(bundles, name, signer, case["case"])
            answer = glass.evaluate(files, bundles[signer]["public.key"], cbom.RecordedAnswer(recorded))
            row = dict(id=case["id"], **answer)
            rows.append(dict(row, classification=classify(row, case)))
        expected = [(r["id"], r["observed"]) for r in reference["rows"] if r["profile"] == name]
        exact = canonical(rows) == canonical(saved["rows"])
        same = [(r["id"], r["first_failure"] or r["decision"]) for r in rows] == expected
        summary[name] = dict(cases=len(rows), rows_sha256=cbom.sha(rows),
                             status="MATCH" if exact and same else "DIFFERENT")
    return summary


def check_kem(observation, cases):
    from pqcr.receipt import check_id
    require(observation.keys() == {"providers", "outcomes"}, "KEM_FIELDS")
    providers = observation["providers"]
    require(providers.keys() == {"A", "B"}, "KEM_PROVIDERS")
    for role, info in providers.items():
        if info in ("UNSUPPORTED", "PROVIDER_ERROR"):
            continue
        check_id(info["native_sha256"])
        expected = ("cryptography", "50.0.0", "OpenSSL 4.0.1 9 Jun 2026") if role == "A" else (
            "pqcrypto", "0.3.4", "PQCLEAN_MLKEM768_CLEAN")
        require(info == dict(zip(("package", "version", "backend", "native_sha256"),
                                 (*expected, info["native_sha256"]))), "KEM_BUILD")
    require(type(observation["outcomes"]) is list, "KEM_COVERAGE")
    for row, value in zip(cases, observation["outcomes"], strict=True):
        pair = [providers[row[k]] for k in ("key_generator", "encapsulator")]
        if "PROVIDER_ERROR" in pair:
            require(value == "PROVIDER_ERROR", "KEM_ERROR")
        elif "UNSUPPORTED" in pair:
            require(value == "UNSUPPORTED", "KEM_UNSUPPORTED")
        else:
            allowed = ("AGREED", "DISAGREED") if row["expected"] in ("AGREED", "DISAGREED") else (row["expected"],)
            require(value in (*allowed, "UNSUPPORTED", *FAILURES), "KEM_OUTCOME")


def validate(name, raw, registry, cases, host):
    from pqcr import cbom
    if "error" in raw:
        require(raw.keys() == {"error"} and raw["error"] in BLOCKED + FAILURES, "BAD_ERROR")
        return
    require(raw.keys() == {"observation", "environment"}, "LIVE_FIELDS")
    env = raw["environment"]
    cbom.validate_environment(env)
    require(env["isolated"] == 1 and all(env[k] == host[k] for k in ("system", "machine")), "RUNTIME")
    if name == KEM:
        check_kem(raw["observation"], cases)
    else:
        cbom.validate_observation(*registry[name], raw["observation"])


def attempt(python, root, name, registry, cases, host):
    from pqcr.receipt import canonical, parse
    if python is None:
        return dict(error="NOT_PREPARED")
    try:
        call = subprocess.run([python, "-I", "-B", HERE / "live.py", name], cwd=root,
                              capture_output=True, stdin=subprocess.DEVNULL, env={}, timeout=240)
    except FileNotFoundError:
        return dict(error="INTERPRETER_UNAVAILABLE")
    except subprocess.TimeoutExpired:
        return dict(error="TIMEOUT")
    except OSError:
        return dict(error="WORKER_FAILED")
    if call.returncode:
        return dict(error="WORKER_FAILED")
    try:
        raw = parse(call.stdout)
        require(canonical(raw) == call.stdout, "LIVE_ENCODING")
        validate(name, raw, registry, cases, host)
        return raw
    except INVALID:
        return dict(error="MALFORMED_OUTPUT")


def comparison(name, raw, cases):
    if "error" in raw:
        outcome = raw["error"]
        states = [(outcome, UNKNOWN if outcome in BLOCKED else FAILED)] * len(cases)
    elif name == KEM:
        states = []
        for case, outcome in zip(cases, raw["observation"]["outcomes"], strict=True):
            status = (FAILED if outcome in FAILURES else UNSUPPORTED if outcome == "UNSUPPORTED"
                      else MATCH if outcome == case["observed"] else DIFFERENT)
            states.append((outcome, status))
    else:
        states = []
        for case, row in zip(cases, raw["observation"]["rows"], strict=True):
            require(case["id"] == row["id"], "CASE_ID")
            outcome = row.get("reason") or row["first_failure"] or row["decision"]
            status = {"UNSUPPORTED": UNSUPPORTED, "EXECUTION_ERROR": FAILED,
                      "UNEXECUTED": UNKNOWN}.get(row["status"], MATCH if outcome == case["observed"] else DIFFERENT)
            states.append((outcome, status))
    return [dict(id=r["id"], observed=value, classification=status)
            for r, (value, status) in zip(cases, states, strict=True)]


def record(run_id, actor, kind, host, inventory, protocol, registry, reference, attempts):
    from pqcr import cbom
    from pqcr.receipt import canonical
    require(re.fullmatch("[a-f0-9]{32}", run_id) and re.fullmatch("[A-Za-z0-9_-]{1,40}", actor), "LABEL")
    require(kind in ("AUTOMATION", "OPERATOR_DECLARED") and attempts.keys() == set(PROFILES), "PLAN")
    target = terrain(host)
    rows, builds, runtime, binaries = [], {}, {}, {}
    for name in PROFILES:
        cases = [r for r in reference["rows"] if r["profile"] == name]
        raw = attempts[name]
        validate(name, raw, registry, cases, host)
        rows.extend(comparison(name, raw, cases))
        runtime[name] = raw.get("environment")
        builds[name], binaries[name] = {}, {}
        for role in "AB":
            info = raw.get("observation", {}).get("providers", {}).get(role)
            if name != KEM and info:
                info = info.get("observed")
            builds[name][role] = info
            old = reference["cbom"]["observed"]["providers"][KEM if name == KEM else "ML-DSA-65"][role]
            binaries[name][role] = (("SAME" if info["native_sha256"] == old["native_sha256"] else "DIFFERENT")
                                    if isinstance(info, dict) else UNKNOWN)
    totals = Counter(r["classification"] for r in rows)
    require(len(rows) == len({r["id"] for r in rows}) == 76, "COVERAGE")
    summary = {k: totals[k] for k in CATEGORIES}
    sources = {**TOOLS, **{f"terrain/{n}": digest(pkg.read(HERE / n)) for n in ("study.py", "live.py")}}
    bill = dict(schema="pqcr.terrain-cbom.v1", run_id=run_id, reference_sha256=BASE,
                profiles={k: v[0]["profile_identity"] for k, v in registry.items()},
                kem_profile_sha256=reference["cbom"]["declared"]["kem_profile_sha256"],
                sources=sources, requirements_sha256=TOOLS.get(f"terrain/{host['machine']}.txt"),
                runtime=runtime, providers=builds, native_vs_x86=binaries)
    receipt = dict(schema="pqcr.terrain.v1", run_id=run_id, operator=actor, operator_kind=kind,
                   independence="UNVERIFIED", host=host, terrain=target, package=inventory,
                   protocol=protocol, cbom_sha256=cbom.sha(bill), attempts_sha256=cbom.sha(attempts),
                   cases_sha256=cbom.sha(rows), summary=summary,
                   status="MATCH" if totals[MATCH] == 76 and all(
                       v["status"] == "MATCH" for v in protocol.values()) else "INCOMPLETE_OR_DIFFERENT")
    receipt["receipt_identity"] = digest(b"PQCR/terrain/v1\0" + canonical(receipt))
    return dict(receipt=receipt, cbom=bill, attempts=attempts, cases=rows)


def audit(path, pin, context):
    from pqcr.receipt import canonical, check_id, parse
    check_id(pin)
    data = pkg.read(path, 65536)
    require(digest(data) == pin, "RECORD_PIN")
    obj = parse(data)
    saved = obj["receipt"]
    rebuilt = record(saved["run_id"], saved["operator"], saved["operator_kind"], saved["host"],
                     *context, obj["attempts"])
    require(canonical(rebuilt) == data, "RECORD_DRIFT")
    return rebuilt


def collect(args, root, context):
    from pqcr.receipt import canonical, parse
    run_id = uuid4().hex
    host = operator()
    terrain(host)
    pkg.plain(args.output)
    require(not args.output.exists(), "EXISTS")
    inventory, protocol, registry, reference = context
    attempts = {}
    for name in PROFILES:
        cases = [r for r in reference["rows"] if r["profile"] == name]
        attempts[name] = attempt(args.python, root, name, registry, cases, host)
    result = record(run_id, args.operator, args.kind, host, *context, attempts)
    data = canonical(result)
    require(parse(data) == result, "SIZE")
    with args.output.open("xb") as f:
        f.write(data)
    return audit(args.output, digest(data), context)


def report(result):
    from pqcr import cbom
    receipt = result["receipt"]
    return dict(record_sha256=cbom.sha(result), terrain=receipt["terrain"], operator=receipt["operator"],
                independence=receipt["independence"], package=receipt["package"]["status"],
                protocol=receipt["protocol"], live=receipt["summary"], status=receipt["status"])


def check(context):
    results = []
    for line in pkg.read(HERE / "records.sha256", 1024).decode("ascii").splitlines():
        pin, name = line.split("  ")
        require(name in ("control.json", "blocked.json", "arm64.json"), "NAME")
        result = audit(ROOT / "evidence/PQCR-204" / name, pin, context)
        results.append(report(result))
    require([r["terrain"] for r in results] == ["CONTROL", "CONTROL", "TARGET"] and
            [r["status"] for r in results] == ["MATCH", "INCOMPLETE_OR_DIFFERENT", "MATCH"] and
            results[1]["live"][UNKNOWN] == 76, "RETAINED")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=ZIP)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check")
    run = actions.add_parser("run")
    run.add_argument("output", type=Path)
    run.add_argument("--python", type=Path, help="prepared interpreter, omit to record blocked capabilities")
    run.add_argument("--operator", required=True)
    run.add_argument("--kind", choices=["AUTOMATION", "OPERATOR_DECLARED"], default="OPERATOR_DECLARED")
    verify = actions.add_parser("verify")
    verify.add_argument("path", type=Path)
    verify.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "transfer"
            inventory, reference = prepare(args.package, root)
            sys.path.insert(0, str(root / "src"))
            from pqcr import profiles
            registry = profiles.registry(root / "profiles", root)
            protocol = replay(root, registry, reference)
            context = inventory, protocol, registry, reference
            if args.action == "check":
                print(json.dumps(check(context), indent=2))
                return 0
            if args.action == "verify":
                result = audit(args.path, args.sha256, context)
            else:
                if args.python:
                    args.python = args.python.absolute()
                result = collect(args, root, context)
            answer = report(result)
            print(json.dumps(answer, indent=2))
            return int(answer["status"] != "MATCH")
    except INVALID + (OSError, RuntimeError, subprocess.SubprocessError, pkg.BadZipFile) as exc:
        reason = str(exc) if isinstance(exc, pkg.Invalid) else "INVALID_INPUT_OR_RUNTIME"
        parser.exit(2, f"PQCR-204: {reason}\n")


if __name__ == "__main__":
    sys.exit(main())
