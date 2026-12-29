"""PQCR-202A. Deterministic synthetic qualification of the frozen PQCR-202 package."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package as pkg

SOURCE = ROOT / "evidence/PQCR-202/PQCR-202-v1.zip"
PIN = "0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07"
IDENTITY = "69a7f3bb3e7587ba49703d126d8018fd477c0654ac2c32a74b62488bf71c247d"
RETAINED = ROOT / "evidence/PQCR-202A"
LIMITS = dict(construct=1000, transfer=1000, parity=1000, recovery=100, mutation=100)
MODES = ("zip-stop", "zip-kill", "restore-stop", "restore-kill")
VARIANTS = ("original", "extra", "missing", "byte")
HISTORY = ("ledger", "report", "R1a", "R1b", "R2", "R3", "cbom", "orphan", "cycle", "receipt")
REJECTIONS = {"orphan": "MISSING_PARENT", "cycle": "CORRECTION_CYCLE", "receipt": "EVIDENCE_LINKS"}
LOG = "cycles.jsonl"


def schedule():
    for i in range(1, 1001):
        for lane in ("construct", "transfer", "parity"):
            yield lane, i
        if i % 10 == 0:
            yield "recovery", i // 10
            yield "mutation", i // 10


def cut(i, files, size):
    mode = MODES[(i - 1) % 4]
    # Vary the checkpoint but always leave at least one missing byte or member.
    count = len(files) if mode.startswith("restore") else size
    return mode, 1 + ((i - 1) * 7919 % (count - 1))


def mutate(files, i):
    """One fresh historical change. Reseal the edited manifest before validation."""
    variant = HISTORY[(i - 1) % len(HISTORY)]
    result = files.copy()
    body = json.loads(files[pkg.MANIFEST])
    del body["package_identity"]
    history = body["evidence"]["records"]
    token = pkg.digest(f"mutation-{i}".encode())
    if variant == "cycle":
        history[0].update(identity=token, corrects=history[1]["identity"], reason="SETUP")
        history[1]["corrects"] = token
    elif variant == "orphan":
        history[1]["corrects"] = token
    elif variant == "receipt":
        body["evidence"]["runs"][i % 6]["receipt_identity"] = token
    else:
        names = {"ledger": "tests/fixtures/ledger/golden.json",
                 "report": "evidence/PQCR-001A/archive/report.json",
                 "cbom": "evidence/PQCR-201/partial.json"}
        names.update({r["label"]: f"evidence/PQCR-006/records/{r['identity']}.json" for r in history})
        name = names[variant]
        raw = bytearray(result[name])
        raw[(i * 37) % len(raw)] ^= 1
        result[name] = bytes(raw)
        body["members"] = [pkg.member(name, result[name]) if m["path"] == name else m
                           for m in body["members"]]
    result[pkg.MANIFEST] = pkg.encode(pkg.seal(body))
    return result


def diagnostic_input(payload, i):
    files = payload.copy()
    variant = VARIANTS[(i - 1) % 4]
    name = sorted(files)[(i // 4) % len(files)]
    if variant == "extra":
        files[f"extra-{i}"] = b"x"
    elif variant == "missing":
        del files[name]
    elif variant == "byte":
        files[name] += b"!"
    return files


def decide(payload, evidence, trace=None):
    """Use the same policy with and without a stage trace. No raw file data in diagnostics."""
    def enter(stage):
        if trace is not None:
            trace.append(stage)

    try:
        enter("SOURCES")
        pkg.check_sources(payload)
        enter("HISTORY")
        pkg.corrections(evidence["records"])
        enter("MANIFEST")
        identity = pkg.manifest(payload, evidence)["package_identity"]
        return dict(decision="ACCEPT", identity=identity)
    except pkg.Invalid as exc:
        return dict(decision="REJECT", reason=str(exc))


def rejection(fn, *args):
    try:
        fn(*args)
    except pkg.Invalid as exc:
        return str(exc)
    return "ACCEPTED"


def worker(directory, mode, count):
    """Interrupt only this disposable child at a reproducible, incomplete write."""
    data = pkg.read(SOURCE, pkg.MAX)
    pkg.require(pkg.digest(data) == PIN, "BASELINE")

    def interrupt():
        if mode.endswith("kill"):
            os.kill(os.getpid(), signal.SIGKILL)
        raise SystemExit(75)

    if mode.startswith("zip"):
        with (directory / "partial").open("xb") as stream:
            stream.write(data[:count])
            stream.flush()
            os.fsync(stream.fileno())
            interrupt()
    else:
        class InterruptedRestore(dict):
            def items(self):
                for index, pair in enumerate(super().items()):
                    if index == count:
                        interrupt()
                    yield pair

        pkg.stage(InterruptedRestore(pkg.unpack(data)), directory / "partial")
    raise RuntimeError("checkpoint not reached")


def fragment(path):
    if path.is_file():
        return pkg.read(path, pkg.MAX)
    return pkg.pack({p.relative_to(path).as_posix(): pkg.read(p)
                     for p in path.rglob("*") if p.is_file()})


def stop(directory, mode, count):
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", __file__, "_worker",
                           str(directory), mode, str(count)], capture_output=True, timeout=20)
    partial = directory / "partial"
    return dict(exit_code=proc.returncode, fragment=pkg.digest(fragment(partial)),
                verdict=rejection(pkg.load, partial, PIN))


def transfer(directory, data):
    """Move through a second file, then re-read the entire restored tree."""
    sent = directory / "outgoing.zip"
    with sent.open("xb") as stream:
        stream.write(data)
    received = directory / "incoming.zip"
    shutil.copyfile(sent, received)
    raw = pkg.read(received, pkg.MAX)
    pkg.require(pkg.digest(raw) == PIN, "TRANSFER_DRIFT")
    restored = directory / "restored"
    pkg.stage(pkg.unpack(raw), restored)
    result = pkg.pack(pkg.collect(restored))
    return dict(received=pkg.digest(raw), restored=pkg.digest(result))


class Trial:
    def __init__(self):
        self.source = pkg.digest(Path(__file__).read_bytes())
        self.data = pkg.read(SOURCE, pkg.MAX)
        pkg.require(pkg.digest(self.data) == PIN, "BASELINE")
        self.files = pkg.unpack(self.data)
        obj = pkg.verify(self.files)
        pkg.require(obj["package_identity"] == IDENTITY, "IDENTITY")
        self.evidence = obj["evidence"]
        self.payload = {k: v for k, v in self.files.items() if k != pkg.MANIFEST}

    def expected(self, lane, i):
        if lane == "construct":
            return [dict(identity=IDENTITY, archive=PIN)]
        if lane == "transfer":
            return [dict(received=PIN, restored=PIN)]
        if lane == "parity":
            variant = VARIANTS[(i - 1) % 4]
            if variant == "original":
                result = dict(decision="ACCEPT", identity=IDENTITY)
                trace = ["SOURCES", "HISTORY", "MANIFEST"]
            else:
                target = sorted(self.payload)[(i // 4) % len(self.payload)]
                if variant == "extra":
                    reason = "CLOSURE"
                elif target == pkg.INDEX:
                    reason = "SOURCE_INDEX"
                else:
                    reason = "SOURCE_BYTES" if variant == "byte" else "CLOSURE"
                result = dict(decision="REJECT", reason=reason)
                trace = ["SOURCES"]
            return [dict(variant=variant, plain=result, traced=result, stages=trace)]
        if lane == "recovery":
            mode, count = cut(i, self.files, len(self.data))
            if mode.startswith("zip"):
                prefix, reason = self.data[:count], "TRANSPORT_PIN"
            else:
                members = dict(list(self.files.items())[:count])
                prefix = pkg.pack(members)
                reason = "CLOSURE" if pkg.INDEX in members else "MISSING_OR_SPECIAL"
            code = -signal.SIGKILL if mode.endswith("kill") else 75
            return [dict(mode=mode, checkpoint=count, exit_code=code, fragment=pkg.digest(prefix),
                         verdict=reason), dict(received=PIN, restored=PIN, preserved=pkg.digest(prefix))]
        variant = HISTORY[(i - 1) % 10]
        return [dict(variant=variant, archive=pkg.digest(pkg.pack(mutate(self.files, i))),
                     verdict=REJECTIONS.get(variant, "SOURCE_BYTES"))]

    def exercise(self, lane, i, emit):
        if lane == "construct":
            # A deterministic permutation varies insertion order, never the admitted bytes.
            keys = sorted(self.payload, key=lambda k: pkg.digest(f"{i}/{k}".encode()))
            files = {k: self.payload[k] for k in keys}
            pkg.check_sources(files)
            obj = pkg.manifest(files, self.evidence)
            files[pkg.MANIFEST] = pkg.encode(obj)
            emit(dict(identity=obj["package_identity"], archive=pkg.digest(pkg.pack(files))))
        elif lane == "transfer":
            with TemporaryDirectory() as tmp:
                emit(transfer(Path(tmp), self.data))
        elif lane == "parity":
            inputs = diagnostic_input(self.payload, i)
            stages = []
            plain = decide(inputs.copy(), self.evidence)
            traced = decide(inputs.copy(), self.evidence, stages)
            emit(dict(variant=VARIANTS[(i - 1) % 4], plain=plain, traced=traced, stages=stages))
        elif lane == "recovery":
            with TemporaryDirectory() as tmp:
                folder = Path(tmp)
                mode, count = cut(i, self.files, len(self.data))
                interrupted = stop(folder, mode, count)
                emit(dict(mode=mode, checkpoint=count, **interrupted))
                retry = folder / "retry"
                retry.mkdir()
                recovered = transfer(retry, self.data)
                emit(dict(**recovered, preserved=pkg.digest(fragment(folder / "partial"))))
        elif lane == "mutation":
            changed = pkg.pack(mutate(self.files, i))
            emit(dict(variant=HISTORY[(i - 1) % 10], archive=pkg.digest(changed),
                      verdict=rejection(pkg.verify, pkg.unpack(changed))))


def event(number, lane, sample, attempt, result):
    return pkg.encode(dict(cycle=number, lane=lane, sample=sample, attempt=attempt, result=result)) + b"\n"


def execute(trial, stream):
    for number, (lane, sample) in enumerate(schedule(), 1):
        attempts = 0

        def emit(result):
            nonlocal attempts
            attempts += 1
            stream.write(event(number, lane, sample, attempts, result))
            stream.flush()

        try:
            trial.exercise(lane, sample, emit)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            # A harness failure never counts as an expected rejection.
            emit(dict(error=type(exc).__name__))


def assess(trial, data):
    rows = iter(data.splitlines(keepends=True))
    passed = Counter()
    recovered = Counter()
    mutations = set()
    attempts = 0
    first = None
    issues = dict(silent_loss=0, undeclared_acceptance=0, unexplained_drift=0)
    for number, (lane, sample) in enumerate(schedule(), 1):
        expected = trial.expected(lane, sample)
        ok = True
        for attempt, target in enumerate(expected, 1):
            line = next(rows, b"")
            pkg.require(0 < len(line) <= 2048, "MISSING_OR_OVERSIZED")
            record = json.loads(line.decode("utf-8"))
            pkg.require(type(record) is dict and type(record.get("result")) is dict, "BAD_RECORD")
            observed = record["result"]
            pkg.require(line == event(number, lane, sample, attempt, observed), "ORDER_OR_ENCODING")
            attempts += 1
            if line != event(number, lane, sample, attempt, target):
                ok = False
                first = first or dict(cycle=number, lane=lane, sample=sample, attempt=attempt)
                if observed.get("verdict") == "ACCEPTED" or (
                        lane == "parity" and target["plain"]["decision"] == "REJECT" and
                        any(isinstance(observed.get(k), dict) and observed[k].get("decision") == "ACCEPT"
                            for k in ("plain", "traced"))):
                    issues["undeclared_acceptance"] += 1
                elif any(observed.get(k) != target[k] for k in ("restored", "preserved") if k in target):
                    issues["silent_loss"] += 1
                else:
                    issues["unexplained_drift"] += 1
                if "error" in observed:
                    break
        if ok:
            passed[lane] += 1
            if lane == "recovery":
                recovered[expected[0]["mode"]] += 1
            elif lane == "mutation":
                mutations.add(observed["archive"])
    pkg.require(next(rows, None) is None, "EXTRA_RECORD")
    pkg.require(pkg.digest(Path(__file__).read_bytes()) == trial.source, "HARNESS_DRIFT")
    qualified = (first is None and passed == LIMITS and attempts == 3300
                 and len(mutations) == 100 and recovered == {m: 25 for m in MODES})
    return dict(schema="pqcr.long-haul.v1", canonicalization="pqcr.jcs-subset.v1",
                scope="SYNTHETIC", status="QUALIFIED" if qualified else "FAILED",
                source_sha256=trial.source, package_identity=IDENTITY,
                zip_sha256=PIN, log_sha256=pkg.digest(data), attempts=attempts, planned=LIMITS,
                matched={k: passed[k] for k in LIMITS}, cycles=sum(LIMITS.values()),
                recovered_by_mode=dict(recovered), distinct_mutations_rejected=len(mutations),
                passed=sum(passed.values()), first_failure=first, issues=issues)


def qualify(root):
    pkg.plain(root)
    root.mkdir()
    trial = Trial()
    with (root / LOG).open("xb") as stream:
        execute(trial, stream)
    pkg.require(pkg.read(SOURCE, pkg.MAX) == trial.data, "SOURCE_DRIFT")
    pkg.verify(trial.files)
    result = assess(trial, pkg.read(root / LOG, pkg.MAX))
    with (root / "summary.json").open("xb") as stream:
        stream.write(pkg.encode(result) + b"\n")
    return result


def check(root):
    pkg.plain(root)
    pkg.require(root.is_dir() and {p.name for p in root.iterdir()} == {LOG, "summary.json"}, "INVENTORY")
    result = assess(Trial(), pkg.read(root / LOG, pkg.MAX))
    pkg.require(pkg.read(root / "summary.json", 4096) == pkg.encode(result) + b"\n", "SUMMARY")
    return result


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "_worker":
        folder, mode, size = sys.argv[2:]
        pkg.require(mode in MODES and 0 < int(size) < pkg.MAX, "WORKER_ARGUMENTS")
        worker(Path(folder), mode, int(size))
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("qualify").add_argument("directory", type=Path)
    commands.add_parser("check").add_argument("directory", type=Path, nargs="?", default=RETAINED)
    args = parser.parse_args()
    try:
        result = qualify(args.directory) if args.action == "qualify" else check(args.directory)
        print(json.dumps(result, indent=2))
        return int(result["status"] != "QUALIFIED")
    except (ValueError, OSError, subprocess.SubprocessError, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, pkg.Invalid) else "INPUT_OR_RUNTIME"
        print(f"PQCR-202A failed: {reason}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
