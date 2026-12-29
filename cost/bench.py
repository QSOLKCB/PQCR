"""PQCR-003. Check public fixtures, characterise verification or audit a saved run."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
from corpus import SIZES, WORKLOADS, digest, load
from evp import OpenSSL, ProviderError
from measure import COUNT, WARMUP, SCOPES, controls, expected
from pqcr.excavation import CheckError
from pqcr.ledger import read_file
from pqcr.receipt import canonical, check_id, parse, require


PAIRS = [(a, w) for w in WORKLOADS for a in SIZES]
HOST_FIELDS = {"utc", "system", "machine", "cpu", "affinity", "python", "openssl", "compiler"}


def host(provider):
    cpu = Path("/proc/cpuinfo").read_text().splitlines()
    affinity = Path("/proc/self/status").read_text().splitlines()
    return dict(utc=datetime.now(timezone.utc).isoformat(), system=platform.platform(),
                machine=platform.machine(), python=platform.python_version(),
                cpu=next((s.split(":", 1)[1].strip() for s in cpu if s.startswith("model name")),
                         "unknown"),
                affinity=next(s.split()[1] for s in affinity if s.startswith("Cpus_allowed_list:")),
                openssl=provider.version, compiler=provider.flags)


def preflight(provider):
    results = {}
    for algorithm, profile in PAIRS:
        name = f"{algorithm}.{profile}"
        try:
            results[name] = controls(provider, load(algorithm, profile))
        except ProviderError:
            results[name] = "PROVIDER_ERROR"
        except (ValueError, OSError):
            results[name] = "INPUT_ERROR"
    return results


def contract():
    return {f"{a}.{w}": expected(w) for a, w in PAIRS}


def statistics(samples):
    require(type(samples) is list and len(samples) == COUNT and
            all(type(v) is int and v > 0 for v in samples), "invalid timing samples")
    ordered = sorted(samples)

    def rank(percent):
        return ordered[(percent * COUNT + 99) // 100 - 1]

    return {"median": rank(50), "p95": rank(95), "p99": rank(99)}


def summarize(raw, algorithm, profile, version):
    obj = parse(raw)
    require(type(obj) is dict and obj.keys() == {
        "algorithm", "workload", "inputs", "controls", "status", "openssl",
        "peak_rss_kib", *SCOPES}, "invalid raw schema")
    require(obj["algorithm"] == algorithm and obj["workload"] == profile
            and obj["openssl"] == version and obj["status"] == "COMPLETE"
            and obj["controls"] == expected(profile), "unqualified timings")
    inputs = load(algorithm, profile).describe()
    require(obj["inputs"] == inputs, "workload differs")
    peak = obj["peak_rss_kib"]
    require(type(peak) is int and peak > 0, "invalid process peak")
    require(canonical(obj) == raw, "noncanonical samples")
    return dict(inputs=inputs, raw_sha256=digest(raw), peak_rss_kib=peak,
                **{scope: statistics(obj[scope]) for scope in SCOPES})


def report(environment, gate, rows):
    require(type(environment) is dict and environment.keys() == HOST_FIELDS
            and all(type(v) is str and 0 < len(v) <= 4096 for v in environment.values()),
            "invalid environment")
    require(gate == contract() and len(rows) == len(PAIRS), "incomplete qualification")
    return dict(schema="pqcr.cost.v1", study_id="PQCR-003", environment=environment,
                preflight=gate, clock="perf_counter_ns", warmup_per_scope=WARMUP,
                samples_per_scope=COUNT, aggregation="nearest-rank", threads=1,
                memory="Linux VmHWM KiB per worker", rows=rows)


def write(path, value):
    raw = canonical(value)
    with path.open("xb") as file:
        file.write(raw)
    return raw


def worker(algorithm, profile):
    try:
        call = subprocess.run([sys.executable, "-I", "-B", str(HERE / "measure.py"),
                               algorithm, profile], stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120)
        obj = parse(call.stdout)
        require(type(obj) is dict, "malformed worker result")
        if call.returncode:
            obj["status"] = "FAILED"
        return obj
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT"}
    except (CheckError, OSError):
        return {"status": "WORKER_ERROR"}


def run(folder):
    require(not folder.resolve().is_relative_to(HERE.parent / "studies"), "choose a new results path")
    folder.mkdir(mode=0o700)
    try:
        provider = OpenSSL()
        environment = host(provider)
    except (OSError, AttributeError, StopIteration):
        write(folder / "failure.json", {"status": "ENVIRONMENT_UNAVAILABLE"})
        raise CheckError("Linux system OpenSSL or host metadata unavailable") from None
    gate = preflight(provider)
    rows, failures = [], []
    if gate == contract():
        for algorithm, profile in PAIRS:
            name = f"{algorithm}.{profile}.json"
            raw = write(folder / name, worker(algorithm, profile))
            try:
                rows.append(summarize(raw, algorithm, profile, provider.version))
            except CheckError:
                failures.append(name)
    if gate != contract() or failures:
        write(folder / "failure.json", dict(environment=environment, preflight=gate,
                                            failed_workers=failures))
        raise CheckError("qualification failed, see failure.json")
    data = report(environment, gate, rows)
    return data, digest(write(folder / "report.json", data))


def verify(folder, identity):
    check_id(identity)
    names = [f"{a}.{w}.json" for a, w in PAIRS]
    require(folder.is_dir() and not folder.is_symlink() and
            {p.name for p in folder.iterdir()} == {"report.json", *names}, "inventory differs")
    raw = read_file(folder / "report.json")
    require(digest(raw) == identity, "report digest differs")
    saved = parse(raw)
    require(type(saved) is dict and type(saved.get("environment")) is dict, "invalid report")
    env = saved["environment"]
    rows = [summarize(read_file(folder / name), a, w, env.get("openssl"))
            for name, (a, w) in zip(names, PAIRS)]
    rebuilt = report(env, saved.get("preflight"), rows)
    require(canonical(rebuilt) == raw, "reported statistics or bindings differ")
    return rebuilt, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("check", help="run all functional controls without timing")
    modes.add_parser("run", help="measure into a new directory").add_argument("directory", type=Path)
    audit = modes.add_parser("verify", help="recompute saved statistics without timing")
    audit.add_argument("directory", type=Path)
    audit.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            data, identity = verify(args.directory, args.sha256)
        elif args.command == "check":
            provider = OpenSSL()
            results = preflight(provider)
            print(json.dumps(dict(openssl=provider.version, controls=results), indent=2))
            return int(results != contract())
        else:
            data, identity = run(args.directory)
    except CheckError as error:
        parser.exit(1, f"PQCR-003: {error}\n")
    except (OSError, ValueError, AttributeError, RuntimeError, StopIteration):
        parser.exit(1, "PQCR-003: check local files and Linux system OpenSSL 3.5+ availability\n")
    print(json.dumps(dict(report_sha256=identity, environment=data["environment"],
                          n=COUNT, rows=data["rows"]), indent=2))


if __name__ == "__main__":
    sys.exit(main())
