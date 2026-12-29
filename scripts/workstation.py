"""Offline audit of EmergentMonk's PQCR-205 and PQCR-206 workstation submission."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from boundary import parity
from durable import study
from durable.study import digest, read, require

DATA = ROOT / "evidence/PQCR-205-206/R1"
REVISION = "90bf418ed367f4c9f5ddaa246a2c83ef5e6994d8"
TREE = "555f6132ddc1c5bad05409058a35d734afbcadd4"
# Supplied separately in the operator's terminal transcript.
ARCHIVE = "f7e912642b0f480cce891872c761f927a34af0b3f9e54284bc5f03a5bad3344f"
RETURNS = {
    "audit": "0b03daf6160a8a13c9296cc77e9f107de767fea6472c6a2a31e32143b60cf3ee",
    "blocked": "394f1fd2641bed1bed2baed6e108d2e8d000e1886956cbe5422b696f7b525ec4",
    "corrected": "afb5577435ffab3c9cf5c5e7f37bbd610fb226b71bfb65360fcd4c21b4650861",
}
INDEX = "0666ad85ebb8600436ec7d2d30c341976593711c8c7e4cf8924545a1e694c981"
STAGES = ("audit verify-audit blocked verify-blocked retained-205 retained-206 "
          "prepare-ada prepare-python prepare-wheels build differential compare-cases.tsv "
          "compare-summary.json proof proof-count live verify-live pins-incoming "
          "pins-reviewer validate-returns").split()


def inventory(folder):
    study.plain(folder)
    study.plain(folder / "parity")
    names = {"environment.txt", "status.tsv", "gnatprove.out", "proof.txt",
             "audit.json", "blocked.json", "corrected.json"}
    require({p.name for p in folder.iterdir()} == names | {"parity", "SHA256SUMS"})
    require({p.name for p in (folder / "parity").iterdir()} == {"cases.tsv", "summary.json"})
    names.update(("parity/cases.tsv", "parity/summary.json"))
    files = {n: read(folder / n, 200000) for n in sorted(names)}
    expected = "".join(f"{digest(data)}  ./{name}\n" for name, data in files.items()).encode()
    require(digest(expected) == INDEX and read(folder / "SHA256SUMS") == expected)
    return dict(files, SHA256SUMS=expected)


def compare_archive(path, files):
    # Never extract or run an uploaded member. Pin the envelope before decoding it.
    raw = read(path, 1 << 20)
    require(digest(raw) == ARCHIVE)
    pending = {"results/" + key: value for key, value in files.items()}
    dirs = {"results", "results/parity"}
    with tarfile.open(fileobj=BytesIO(raw), mode="r:gz") as archive:
        for member in archive:
            if member.isdir():
                require(member.name in dirs)
                dirs.remove(member.name)
            else:
                require(member.isreg() and member.name in pending)
                data = pending.pop(member.name)
                require(member.size == len(data) and archive.extractfile(member).read() == data)
    require(not pending and not dirs)


def check_run(files):
    lines = files["environment.txt"].decode().splitlines()
    require(lines[:4] == ["operator=EmergentMonk", f"revision={REVISION}", f"tree={TREE}",
                          "isolation=--manual"])
    sources = ("checked/prepare.sh", "boundary/admission.ads", "boundary/admission.adb",
               "boundary/boundary.gpr", "boundary/decide.adb", "boundary/prove.sh",
               "boundary/parity.py", "terrain/x86_64.txt")
    pins = [line for line in lines if re.match(r"^[a-f0-9]{64}  ", line)]
    require(pins == [f"{digest(read(ROOT / name))}  {name}" for name in sources])
    rows = ["stage\texpected\tactual\tresult"]
    for stage in STAGES:
        code = int(stage in ("blocked", "verify-blocked"))
        rows.append(f"{stage}\t{code}\t{code}\tOK")
    require(files["status.tsv"] == ("\n".join(rows) + "\n").encode())


def check_proof(files):
    proof, report = files["proof.txt"], files["gnatprove.out"]
    coverage = b"in unit admission, 15 subprograms and packages out of 15 analyzed"
    require(proof.startswith(b"PQCR205-BEGIN\n"))
    require(proof.endswith(report + b"PQCR205-END\n" + coverage + b"\n"))
    require(coverage in report.splitlines())
    require(re.search(rb"^Total +77 +20 \(26%\) +57 \(74%\) +\. +\.$", report, re.M))
    # Compare the complete ordered obligation messages, including source locations.
    def obligations(data):
        return [line for line in data.splitlines() if line.startswith(b"admission.ad")]
    reference = read(ROOT / "evidence/PQCR-205/gnatprove.txt")
    require(len(obligations(proof)) == 77 and obligations(proof) == obligations(reference))
    for name in ("boundary/admission.ads", "boundary/admission.adb", "boundary/boundary.gpr",
                 "boundary/prove.sh", "checked/prepare.sh"):
        require(f"{digest(read(ROOT / name))}  {name}".encode() in proof.splitlines())


def check_parity(files):
    summary = parity.audit()
    for name in ("cases.tsv", "summary.json"):
        require(files["parity/" + name] == read(ROOT / "evidence/PQCR-205" / name, 200000))
    require(summary["matched"] == summary["planned"] == 1500)
    return dict(matched=summary["matched"], cases_sha256=summary["cases_sha256"],
                flow=20, provers=57, justified=0, unproved=0)


def check_returns(files, tmp):
    reviewer = tmp / "reviewer"
    study.stage(reviewer)
    # Verify exactly the bytes already checked, even if the intake folder changes.
    for name, pin in RETURNS.items():
        data = files[name + ".json"]
        require(digest(data) == pin)
        (tmp / name).write_bytes(data)
    outcomes, ids, records = {}, set(), {}
    for name, pin in RETURNS.items():
        cmd = [sys.executable, "-I", "-B", "-S", reviewer / study.ENTRY,
               "verify", tmp / name, "--sha256", pin]
        if name == "corrected":
            cmd.extend(["--parent", tmp / "blocked", "--parent-sha256", RETURNS["blocked"]])
        call = subprocess.run(cmd, cwd=tmp, capture_output=True, timeout=180)
        require(call.returncode == int(name == "blocked") and not call.stderr)
        result = json.loads(call.stdout)
        obj = json.loads(files[name + ".json"])
        receipt = obj["receipt"]
        require(result["record_sha256"] == pin and result["operator"] == "EmergentMonk"
                and result["independence"] == "UNVERIFIED" and receipt["terrain"] == "CONTROL"
                and receipt["operator_kind"] == "OPERATOR_DECLARED")
        require(receipt["host"] == dict(system="Linux", os="ubuntu", version="26.04",
                                        machine="x86_64", python="3.12.13"))
        ids.add(receipt["run_id"])
        baseline = json.loads(read(ROOT / "evidence/PQCR-206" / (name + ".json")))
        require(obj["cases"] == baseline["cases"] and result["protocol"] == baseline["receipt"]["protocol"])
        outcomes[name] = result["status"]
        records[name] = obj
    require(len(ids) == 3 and outcomes == dict(audit="AUDIT_ONLY", blocked="INCOMPLETE_OR_DIFFERENT",
                                              corrected="MATCH"))
    blocked = records["blocked"]["receipt"]["summary"]["UNRESOLVED"]
    corrected = records["corrected"]["receipt"]
    matched = corrected["summary"]["SUPPORTED_AND_MATCHED"]
    require(blocked == matched == 76 and corrected["correction"]["reason"] == "SETUP")
    require(records["corrected"]["cbom"]["native_vs_reference"] ==
            {profile: {"A": "SAME", "B": "SAME"} for profile in study.PROFILES})
    return dict(outcomes=outcomes, blocked_unresolved=blocked, live_matched=matched,
                terrain=corrected["terrain"], cases_sha256=corrected["cases_sha256"])


def audit(archive=None):
    files = inventory(DATA)
    if archive is not None:
        compare_archive(archive, files)
    check_run(files)
    check_proof(files)
    boundary = check_parity(files)
    with TemporaryDirectory() as tmp:
        durable = check_returns(files, Path(tmp))
    return dict(schema="pqcr.workstation-audit.v1", canonicalization=study.FORMAT,
                revision=REVISION, operator="EmergentMonk", isolation="MANUAL_DECLARATION",
                archive_sha256=ARCHIVE if archive is not None else None, verified_files=len(files),
                stages=len(STAGES), providers="NOT_RUN", proof="TRANSCRIPT_CHECKED",
                boundary=boundary, durable=durable)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check"])
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.archive), indent=2))
    except study.ERRORS + (tarfile.TarError, EOFError):
        parser.exit(2, "PQCR workstation evidence check failed\n")


if __name__ == "__main__":
    main()
