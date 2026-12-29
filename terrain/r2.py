"""PQCR-204-R2. Keep the hosted request separate from the frozen terrain returns."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from durable.study import PINS, digest, plain, read, require, setup
from terrain import study

ARCHIVE = study.ZIP.relative_to(ROOT).as_posix()
HANDOFF = {ARCHIVE, "terrain/study.py", "terrain/live.py", "evidence/PQCR-203/update.json", *study.TOOLS}
RECORDS = ("blocked.json", "return.json")
MEMBERS = (*RECORDS, "provenance.json")
MANUAL = "workflow_dispatch"
REPO = "QSOLKCB/PQCR"


def request(actor, trigger, event, ref, workflow, revision, run_id, attempt, pin, confirmed):
    require(pin == study.PIN == PINS[ARCHIVE])
    require(re.fullmatch("[0-9a-f]{40}", revision))
    require(all(re.fullmatch("[1-9][0-9]{0,19}", n) for n in (run_id, attempt)))
    if event == MANUAL:
        require(ref == "refs/heads/main" and confirmed == "true")
        require(actor == trigger and re.fullmatch("[A-Za-z0-9-]{1,39}", actor))
        require(actor.lower() != "github-actions")
        filename = "terrain-r2.yml"
        kind = "OPERATOR_DECLARED"
    else:
        require(event == "pull_request" and confirmed == "false")
        require(re.fullmatch("refs/pull/[1-9][0-9]*/merge", ref))
        filename = "terrain.yml"
        actor = trigger = "github-actions"
        kind = "AUTOMATION"
    require(workflow == f"{REPO}/.github/workflows/{filename}@{ref}")
    return dict(schema="pqcr.terrain-request.v1", event=event, ref=ref, workflow=workflow,
                actor=actor, trigger=trigger, kind=kind, revision=revision, run_id=run_id,
                attempt=attempt, pin=pin, confirmed=confirmed, runner="ubuntu-24.04-arm",
                url=f"https://github.com/{REPO}/actions/runs/{run_id}/attempts/{attempt}")


def validate_request(data):
    obj = json.loads(data)
    expected = request(*(obj[k] for k in ("actor", "trigger", "event", "ref", "workflow",
                                         "revision", "run_id", "attempt", "pin", "confirmed")))
    require(study.encode(expected) == data)
    return expected


def stage(work, env):
    require(env["GITHUB_REPOSITORY"] == REPO)
    req = request(*(env["GITHUB_" + key] for key in (
        "ACTOR", "TRIGGERING_ACTOR", "EVENT_NAME", "REF", "WORKFLOW_REF", "SHA", "RUN_ID",
        "RUN_ATTEMPT")), env["PACKAGE_SHA256"], env["CONFIRMED"])
    plain(work)
    work.mkdir(mode=0o700)
    subprocess.run(["sh", "terrain/handoff.sh", work / "incoming"], cwd=ROOT, check=True)
    check_transfer(work / "incoming")
    (work / "request.json").write_bytes(study.encode(req))


def check_transfer(root):
    paths = {Path(n) for n in HANDOFF}
    directories = {p for name in paths for p in name.parents}
    for folder in directories:
        plain(root / folder)
        require({p.name for p in (root / folder).iterdir()} ==
                {p.name for p in paths | directories if p != Path(".") and p.parent == folder})
    for name in HANDOFF:
        require(digest(read(root / name, 1 << 20)) == PINS[name])


def inventory(folder):
    plain(folder)
    return b"".join(f"{digest(read(folder / name))}  {name}\n".encode() for name in MEMBERS)


def verify(folder, pin, revision, *, manual=True):
    plain(folder)
    require({p.name for p in folder.iterdir()} == {*MEMBERS, "SHA256SUMS"})
    index = read(folder / "SHA256SUMS", 512)
    require(digest(index) == pin and inventory(folder) == index)
    raw = read(folder / "provenance.json", 4096)
    info = json.loads(raw)
    req = validate_request(study.encode(info["request"]))
    require(req["revision"] == revision and (not manual or req["event"] == MANUAL))
    require(info["preparation"] in ("success", "failure"))

    # Reconstruct the comparisons with trusted local tools, never with returned code.
    with TemporaryDirectory() as tmp:
        _, package, reference, registry, protocol = setup(Path(tmp) / "restore")
        context = package, protocol, registry, reference
        control, live = [study.audit(folder / name, line[:64].decode(), context)
                         for name, line in zip(RECORDS, index.splitlines()[:2], strict=True)]
    first, last = control["receipt"], live["receipt"]
    require(first["run_id"] != last["run_id"] and first["host"] == last["host"])
    require(first["terrain"] == "TARGET" and re.fullmatch(r"3\.12\.\d+", first["host"]["python"]))
    for receipt in (first, last):
        require(receipt["operator"] == req["actor"] and receipt["operator_kind"] == req["kind"])
        require(receipt["independence"] == "UNVERIFIED")
    require(all(a == {"error": "NOT_PREPARED"} for a in control["attempts"].values()))
    require(first["summary"][study.UNKNOWN] == 76)
    for value in live["cbom"]["runtime"].values():
        if value is not None:
            require(value["runtime"] == "CPython" and value["python"] == last["host"]["python"])
    if info["preparation"] == "failure":
        require(all(a == {"error": "INTERPRETER_UNAVAILABLE"} for a in live["attempts"].values()))
    exits = [1, int(last["status"] != "MATCH")]
    require(raw == study.encode(dict(request=req, preparation=info["preparation"], exits=exits)))
    return dict(**info, blocked=study.report(control), live=study.report(live),
                native_vs_x86=live["cbom"]["native_vs_x86"], evidence_sha256=pin)


def collect(work, preparation):
    req = validate_request(read(work / "request.json"))
    incoming = work / "incoming"
    check_transfer(incoming)
    require(preparation in ("success", "failure"))
    python = work / ("providers/bin/python" if preparation == "success" else "unavailable")
    pending = work / "pending"
    pending.mkdir(mode=0o700)
    exits = []
    for name in RECORDS:
        args = [sys.executable, "-I", "-B", "-S", "terrain/study.py", "run", pending / name,
                "--operator", req["actor"], "--kind", req["kind"]]
        if name == "return.json":
            args.extend(["--python", python])
        result = subprocess.run(args, cwd=incoming, env={}, stdout=subprocess.DEVNULL)
        exits.append(result.returncode)
    check_transfer(incoming)
    meta = dict(request=req, preparation=preparation, exits=exits)
    (pending / "provenance.json").write_bytes(study.encode(meta))
    index = inventory(pending)
    (pending / "SHA256SUMS").write_bytes(index)
    report = verify(pending, digest(index), req["revision"], manual=False)
    pending.rename(work / "public")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("stage").add_argument("folder", type=Path)
    run = commands.add_parser("collect")
    run.add_argument("folder", type=Path)
    run.add_argument("preparation", choices=("success", "failure"))
    review = commands.add_parser("verify")
    review.add_argument("folder", type=Path)
    review.add_argument("--sha256", required=True)
    review.add_argument("--revision", required=True)
    args = parser.parse_args()
    path = args.folder.absolute()
    try:
        if args.action == "stage":
            stage(path, os.environ)
            return 0
        if args.action == "collect":
            report = collect(path, args.preparation)
        else:
            report = verify(path, args.sha256, args.revision)
        print(json.dumps(report, indent=2))
        return report["exits"][1]
    except study.INVALID + (OSError, RuntimeError, subprocess.SubprocessError, study.pkg.BadZipFile):
        parser.exit(2, f"PQCR-204-R2: invalid {args.action} inputs or runtime\n")


if __name__ == "__main__":
    sys.exit(main())
