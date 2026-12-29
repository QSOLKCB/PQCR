"""PQCR-006 v1. Offline replay and append-only comparison records."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SHA = r"[a-f0-9]{64}"
ALIAS = r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}"
REASONS = ("SETUP", "RECHECK")
REPORT = "373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153"


def require(test):
    if not test:
        raise ValueError("invalid evidence")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def read(path):
    require(not path.is_symlink() and path.is_file())
    with path.open("rb") as stream:
        raw = stream.read(131073)
    require(len(raw) <= 131072)
    return raw


def check(root, pin):
    raw = read(root / "release.json")
    require(digest(raw) == pin)
    release = json.loads(raw)
    require(release["schema"] == "pqcr.release.v1" and release["release"] == "PQCR-006-v1")
    expected = {item["path"]: item for item in release["members"]}
    require(len(expected) == len(release["members"]) and "release.json" not in expected)
    require(all(re.fullmatch(r"(?:archive/(?:[AB]/)?)?[a-zA-Z0-9_-]+(?:[.][a-zA-Z0-9]+)?", name)
                for name in expected))
    dirs = {str(parent) for name in expected for parent in Path(name).parents}
    seen = set()
    for folder in sorted(dirs, key=lambda p: len(Path(p).parts)):
        path = root / folder
        require(not path.is_symlink() and path.is_dir())
        for entry in path.iterdir():
            name = entry.relative_to(root).as_posix()
            require(not entry.is_symlink())
            if name in dirs or name == "release.json":
                continue
            require(name in expected)
            data = read(entry)
            require(expected[name] == dict(path=name, bytes=len(data), sha256=digest(data)))
            seen.add(name)
    require(seen == expected.keys())
    require(digest(read(root / "archive/report.json")) == REPORT)


def witness(root):
    spec = importlib.util.spec_from_file_location("witness", root / "verify.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def providers(w):
    try:
        backends = w.providers()
        from cryptography.hazmat.bindings import _rust
        from pqcrypto._sign import ml_dsa_65
        native = {}
        for label, module in (("A", _rust), ("B", ml_dsa_65)):
            with open(module.__file__, "rb") as stream:
                native[label] = hashlib.file_digest(stream, "sha256").hexdigest()
        return backends, native
    except (ImportError, w.Disagreement):
        return None, "UNSUPPORTED"
    except Exception:
        return None, "EXECUTION_ERROR"


def compare(root, w, native, answers, live=None):
    """Record native answers on a run. On audit, rederive all claims from them."""
    original = json.loads(read(root / "archive/report.json"))
    env = json.loads(read(root / "environment.json"))
    reference = {label: env["providers"][label]["native_sha256"] for label in "AB"}
    pins, bundles = w.load_inputs(root / "archive", root / "pins.json")
    plan = w.plan()
    seen = set()
    if isinstance(native, dict):
        require(native.keys() == reference.keys() and all(re.fullmatch(SHA, h) for h in native.values()))
    else:
        require(native in ("UNSUPPORTED", "EXECUTION_ERROR"))

    def answer(label, case, *args):
        require(case not in seen)
        seen.add(case)
        if live is not None:
            try:
                ok = w.verify(live[label], *args)
                answers[case] = "ACCEPT" if ok else "REJECT"
            except w.Disagreement as exc:
                answers[case] = ("UNSUPPORTED" if str(exc) == "unsupported provider operation"
                                 else "EXECUTION_ERROR")
        result = answers[case]
        require(result in ("ACCEPT", "REJECT", "EXECUTION_ERROR", "UNSUPPORTED"))
        return result

    controls = []
    if isinstance(native, dict):
        vectors = json.loads(read(root / "vectors.json"))["cases"]
        for label in "AB":
            for v in vectors:
                args = [bytes.fromhex(v[k]) for k in ("pk", "message", "signature")]
                observed = answer(label, f"{label}.{v['source']}.{v['tcId']}", *args)
                controls.append(dict(provider=label, source=v["source"], tcId=v["tcId"],
                                     expected=v["expected"], observed=observed))

    rows = []
    for expected in plan["rows"]:
        case = expected["id"]

        def verify(*args):
            result = answer(expected["verifier"], case, *args)
            if result in ("UNSUPPORTED", "EXECUTION_ERROR"):
                raise w.Disagreement("no verdict")
            return result == "ACCEPT"

        if controls != original["controls"]:
            status = native if isinstance(native, str) else "UNEXECUTED"
        else:
            signer = expected["expected_signer"]
            files = w.specimen(bundles, signer, expected["case"])
            try:
                rows.append(w.evaluate(expected, files, pins[signer], verify))
                continue
            except w.Disagreement:
                status = answers[case]
                require(status in ("UNSUPPORTED", "EXECUTION_ERROR"))
        rows.append(dict(expected=expected, observed=dict(id=case, status=status),
                         classification=status.lower()))
    require(seen == answers.keys())
    summary = w.totals(rows)
    rebuilt = dict(schema="pqcr.archive.v1", study_id="PQCR-001A", algorithm="ML-DSA-65",
                   mode="pure", context_hex="", pins_sha256=pins, controls=controls,
                   providers={"A": "cryptography-50.0.0/OpenSSL", "B": "pqcrypto-0.3.4/PQClean"},
                   vector_sha256=digest(read(root / "vectors.json")),
                   plan_sha256=digest(w.encode(plan)), rows=rows, summary=summary)
    data = w.encode(rebuilt)
    exact = data == read(root / "archive/report.json")
    differences = [r["expected"]["id"] for r, old in zip(rows, original["rows"], strict=True)
                   if r != old]
    if not isinstance(native, dict):
        outcome = native
    elif controls != original["controls"]:
        outcome = "CONTROL_FAILURE"
    elif not exact:
        outcome = "REPORT_DIFFERS"
    elif native != reference:
        outcome = "NATIVE_BUILD_DIFFERS"
    else:
        outcome = "MATCH"
    return dict(outcome=outcome, report_sha256=digest(data), bytes=len(data), expected_sha256=REPORT,
                differing_rows=differences, comparison=rebuilt)


def valid_link(prior, reason):
    return ((prior is None and reason is None) or
            (isinstance(prior, str) and re.fullmatch(SHA, prior) and reason in REASONS))


def record(root, pin, w, metadata, native, answers, live=None):
    require(re.fullmatch(ALIAS, metadata["operator"]))
    require(valid_link(metadata["corrects"], metadata["reason"]))
    require(metadata.keys() == {"operator", "utc", "python", "machine", "system", "corrects", "reason"})
    datetime.strptime(metadata["utc"], "%Y-%m-%dT%H:%M:%S.%fZ")
    for key in ("machine", "python", "system"):
        require(re.fullmatch(ALIAS, metadata[key]))
    result = compare(root, w, native, answers, live)
    return dict(schema="pqcr.operator.v1", release_sha256=pin, metadata=metadata,
                native=native, answers=answers, **result)


def audit(root, pin, w, store, identity):
    require(not store.is_symlink() and store.is_dir() and isinstance(identity, str))
    current = identity
    seen = set()
    while current is not None:
        require(re.fullmatch(SHA, current) and current not in seen and len(seen) < 64)
        seen.add(current)
        raw = read(store / (current + ".json"))
        require(digest(raw) == current)
        obj = json.loads(raw)
        rebuilt = record(root, pin, w, obj["metadata"], obj["native"], obj["answers"])
        require(encode(rebuilt) == raw)
        if current == identity:
            head = rebuilt
        current = rebuilt["metadata"]["corrects"]
    return head, len(seen)


def publish(store, obj):
    data = encode(obj)
    identity = digest(data)
    store.mkdir(exist_ok=True)
    require(not store.is_symlink() and store.is_dir())
    with tempfile.NamedTemporaryFile(dir=store) as stream:
        stream.write(data)
        stream.flush()
        os.link(stream.name, store / (identity + ".json"))
    return identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha256", required=True)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("check")
    run = modes.add_parser("run")
    run.add_argument("store", type=Path)
    run.add_argument("--operator", required=True)
    run.add_argument("--correct")
    run.add_argument("--reason", choices=REASONS)
    verify = modes.add_parser("audit")
    verify.add_argument("store", type=Path)
    verify.add_argument("identity")
    args = parser.parse_args()
    pin = args.sha256
    try:
        check(ROOT, pin)
        if args.command == "check":
            print("PQCR-006-v1 inventory OK", pin)
            return 0
        require(not args.store.resolve().is_relative_to(ROOT))
        w = witness(ROOT)
        if args.command == "run":
            require(not args.store.is_symlink())
            require(re.fullmatch(ALIAS, args.operator) and valid_link(args.correct, args.reason))
            if args.correct:
                _, depth = audit(ROOT, pin, w, args.store, args.correct)
                require(depth < 64)
            metadata = dict(operator=args.operator, system=platform.system(), machine=platform.machine(),
                            python=platform.python_version(), corrects=args.correct, reason=args.reason,
                            utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"))
            live, native = providers(w)
            obj = record(ROOT, pin, w, metadata, native, {}, live)
            identity = publish(args.store, obj)
        else:
            identity = args.identity
        obj, depth = audit(ROOT, pin, w, args.store, identity)
        print(json.dumps(dict(record_sha256=identity, chain_length=depth, outcome=obj["outcome"],
                              report_sha256=obj["report_sha256"], summary=obj["comparison"]["summary"])))
        return int(obj["outcome"] != "MATCH")
    except Exception:
        print("PQCR-006: invalid kit, record, destination or runtime", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
