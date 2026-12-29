"""Deterministic synthetic schedules. Host measurements stay outside receipt IDs."""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns, process_time_ns

from . import glass, ledger, receipt
from .excavation import CheckError
from .receipt import require

CYCLES = 1000
WINDOW = 100
SCENARIOS = ("control", "faults", "interrupted")
EXPECTED = {
    "control": (20, 0, 0, 0, 0),
    "faults": (15, 1, 3, 1, 0),
    "interrupted": (7, 0, 0, 0, 13),
}
# Declared separately from the adapter configuration.
FAULT_RESULTS = {
    "PQCR-001.AA.original": {"status": "DECIDED", "decision": "REJECT",
                             "first_failure": "SIGNATURE"},
    "PQCR-001.AA.changed-manifest": {"status": "UNSUPPORTED", "reason": "CAPABILITY_MISSING"},
    "PQCR-001.AB.changed-manifest": {"status": "EXECUTION_ERROR", "reason": "TIMEOUT"},
    "PQCR-001.BA.changed-manifest": {"status": "EXECUTION_ERROR", "reason": "MALFORMED_OUTPUT"},
    "PQCR-001.BB.changed-manifest": {"status": "EXECUTION_ERROR", "reason": "PROVIDER_ERROR"},
}


def schedule(cycle):
    if cycle % 10 == 0:
        yield "faults"
    if cycle % 100 == 0:
        yield "interrupted"
    yield "control"


def _exercise(directory, cycle, scenario, replay):
    run_id = f"glass-v1-{cycle:04d}-{scenario}"
    plain, _ = glass.attempt(run_id, scenario)
    traced, traces = glass.attempt(run_id, scenario, diagnostics=True)
    raw = receipt.canonical(plain)
    if replay:
        identity = receipt.verify(receipt.seal(raw))["receipt_identity"]
    else:
        identity = ledger.add(directory, raw)

    # Read the persisted record, including unsuccessful cases, before proceeding.
    saved = ledger.read_file(directory / (identity + ".json"))
    record = receipt.verify(saved)
    require(record["receipt_identity"] == identity and record["attempt"] == plain,
            "stored attempt differs")
    require(saved == receipt.seal(receipt.canonical(traced)), "diagnostic parity failed")
    rows = record["attempt"]["observations"]
    require(len(traces) == 20 and all(
        bool(traces[row["id"]]) == (row["status"] != "UNEXECUTED") for row in rows
    ), "diagnostic coverage differs")
    summary = record["summary"]
    require(summary["planned"] == 20 and
            tuple(summary[key] for key in receipt.CATEGORIES) == EXPECTED[scenario],
            "unexpected scenario totals")
    if scenario == "faults":
        for row in rows:
            if row["id"] in FAULT_RESULTS:
                require(row == {"id": row["id"], **FAULT_RESULTS[row["id"]]},
                        "incorrect fault classification")
    if scenario == "interrupted":
        require(all(row.get("reason") == "INTERRUPTED" for row in rows[7:]),
                "incorrect interruption boundary")
    return identity, summary, rows


def _execute(directory, cycles, replay, progress):
    totals = {name: Counter() for name in SCENARIOS}
    digest = hashlib.sha256()
    files = set()
    recoveries = 0
    for cycle in range(1, cycles + 1):
        prefix = None
        for scenario in schedule(cycle):
            try:
                identity, summary, rows = _exercise(directory, cycle, scenario, replay)
                if scenario == "interrupted":
                    prefix = rows[:7]
                elif prefix is not None:
                    require(rows[:7] == prefix, "retry disagrees with interrupted prefix")
                    recoveries += 1
            except CheckError as error:
                raise CheckError(f"cycle {cycle} {scenario} failed: {error}") from None
            except OSError:
                raise CheckError(f"cycle {cycle} {scenario} file operation failed") from None
            files.add(identity + ".json")
            digest.update((identity + "\n").encode("ascii"))
            totals[scenario].update(summary)
        if cycle % WINDOW == 0:
            progress(cycle)
    counts = {key: values["planned"] // 20 for key, values in totals.items()}
    require(len(files) == sum(counts.values()) and files == {p.name for p in directory.iterdir()},
            "receipt inventory differs")
    return {"schema": "pqcr.glass.v1", "scope": "SYNTHETIC", "cycles": cycles,
            "attempts": counts, "recoveries": recoveries,
            "summaries": {key: dict(values) for key, values in totals.items()},
            "receipts_replayed": len(files), "diagnostic_pairs": len(files),
            "ordered_ids_sha256": digest.hexdigest()}


def _snapshot():
    peak = descriptors = None
    if sys.platform.startswith("linux"):
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if Path("/proc/self/fd").is_dir():
            descriptors = len(os.listdir("/proc/self/fd"))
    return perf_counter_ns(), process_time_ns(), peak, descriptors


def _environment():
    package = Path(__file__).resolve().parent
    sources = sorted(package.glob("*.py")) + [package.parents[1] / "scripts/pqcr.py"]
    return {"schema": "pqcr.measurements.v1", "python": platform.python_version(),
            "implementation": platform.python_implementation(), "system": platform.system(),
            "kernel": platform.release(), "architecture": platform.machine(),
            "window_cycles": WINDOW, "baseline_window": 1,
            "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}


def qualify(root):
    """Create a fresh output directory. Preserve intermediate records on failure."""
    try:
        root.mkdir()
    except FileExistsError:
        raise CheckError("qualification needs a new output directory") from None
    directory = root / "receipts"
    directory.mkdir()
    with (root / "measurements.jsonl").open("x", encoding="utf-8") as log:
        def emit(event):
            print(json.dumps(event, sort_keys=True), file=log, flush=True)

        emit(_environment())
        start, cpu, _, _ = _snapshot()
        baseline = None

        def progress(cycle):
            nonlocal start, cpu, baseline
            now, used, peak, fds = _snapshot()
            window = {"wall_ns": now - start, "cpu_ns": used - cpu,
                      "peak_rss_kib": peak, "open_fds": fds}
            if baseline is None:
                baseline = window
            delta = {k: v - baseline[k] for k, v in window.items()
                     if v is not None and baseline[k] is not None}
            emit({"through_cycle": cycle, "window": window, "delta_from_first": delta})
            start, cpu = now, used

        result = _execute(directory, CYCLES, False, progress)
    encoded = receipt.canonical(result)
    with (root / "summary.json").open("xb") as output:
        output.write(encoded)
    return result


def replay(root):
    """Regenerate both lanes and check the exact stored inventory without writes."""
    directory = root / "receipts"
    require(not root.is_symlink() and not directory.is_symlink() and directory.is_dir(),
            "expected qualification directory")
    result = _execute(directory, CYCLES, True, lambda cycle: None)
    require(ledger.read_file(root / "summary.json") == receipt.canonical(result),
            "qualification summary differs")
    return result
