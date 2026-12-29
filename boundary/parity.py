"""Run the compiled PQCR-205 policy or audit the retained differential evidence."""
import argparse
from collections import Counter
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from boundary import corpus, policy
from scripts.package import digest, encode, plain, read, require

RETAINED = ROOT / "evidence/PQCR-205"
TRANSCRIPT = "a7d5a643a62afa5a4981093bc0ec176c6d4ffb48ee29265d340485ba7bc51560"
READER = ROOT / "boundary/obj/decide"
SOURCES = ("boundary/admission.ads", "boundary/admission.adb", "boundary/boundary.gpr",
           "boundary/prove.sh", "checked/prepare.sh", "boundary/decide.adb",
           "boundary/policy.py", "boundary/corpus.py", "boundary/parity.py", "scripts/package.py")


def frame(facts):
    header = [facts.schema, str(len(facts.members)), "".join(map(str, facts.parents))]
    body = [f"{m.size} {m.owner} {policy.ROLES.index(m.role)} {m.name.hex()}" for m in facts.members]
    return ("\n".join(header + body) + "\n").encode("ascii")


def schedule():
    release, media = policy.release()
    rows = [(key, frame(facts), expected, policy.admit(facts))
            for key, facts, expected in corpus.cases(release)]
    counts = Counter(row[2] for row in rows)
    require(len(rows) == len({r[0] for r in rows}) == len({r[1] for r in rows}) == 1500
            and set(counts) == set(policy.STAGES) and len(rows) - counts["MODEL_PASS"] >= 20,
            "COVERAGE")
    return rows, media


def execute(reader, rows):
    try:
        proc = subprocess.run([reader], input=b"".join(r[1] for r in rows),
                              capture_output=True, timeout=30, check=False)
        answers = proc.stdout.decode("ascii").split("\n")
        if (proc.returncode == 0 and not proc.stderr and answers[-1] == ""
                and len(answers) == len(rows) + 1
                and all(s in policy.STAGES for s in answers[:-1])):
            return answers[:-1]
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        pass
    # A failed or ambiguous batch cannot establish any individual decision.
    return ["EXECUTION_ERROR"] * len(rows)


def report(rows, media, answers):
    lines = ["case\tframe_sha256\texpected\tpython\tada"]
    totals = Counter(matched=0, mismatched=0, execution_error=0)
    first = None
    for (key, data, expected, python), ada in zip(rows, answers, strict=True):
        lines.append("\t".join((key, digest(data), expected, python, ada)))
        status = ("execution_error" if ada == "EXECUTION_ERROR" else
                  "matched" if expected == python == ada else "mismatched")
        totals[status] += 1
        if status != "matched" and first is None:
            first = key
    raw = ("\n".join(lines) + "\n").encode("ascii")
    summary = dict(schema="pqcr.boundary.v1", scope="ADMISSION_FACTS",
                   zip_sha256=policy.PIN, payload_media=media, manifest_entries=1,
                   source_sha256={name: digest(read(ROOT / name)) for name in SOURCES},
                   planned=len(rows), **totals, first_failure=first,
                   expected=Counter(row[2] for row in rows), cases_sha256=digest(raw))
    return summary, raw


def record(output, reader):
    plain(output)
    output.mkdir()
    rows, media = schedule()
    summary, raw = report(rows, media, execute(reader, rows))
    for name, data in (("cases.tsv", raw), ("summary.json", encode(summary))):
        with (output / name).open("xb") as stream:
            stream.write(data)
    return summary


def audit(folder=RETAINED):
    """Compare every retained field to the required all-match transcript."""
    plain(folder)
    require({p.name for p in folder.iterdir()} == {"summary.json", "cases.tsv", "gnatprove.txt"},
            "INVENTORY")
    rows, media = schedule()
    summary, raw = report(rows, media, [row[2] for row in rows])
    require(summary["first_failure"] is None and read(folder / "cases.tsv") == raw
            and read(folder / "summary.json") == encode(summary), "DIFFERENTIAL")
    proof = read(folder / "gnatprove.txt")
    require(digest(proof) == TRANSCRIPT, "TRANSCRIPT")
    for name in SOURCES[:5]:
        line = f"{summary['source_sha256'][name]}  {name}"
        require(line.encode() in proof.splitlines(), "PROOF_SOURCE")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("check")
    run = commands.add_parser("run")
    run.add_argument("output", type=Path)
    run.add_argument("--reader", type=Path, default=READER)
    args = parser.parse_args()
    try:
        result = audit() if args.operation == "check" else record(args.output, args.reader)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        print("PQCR-205 input, evidence or publication error", file=sys.stderr)
        return 2
    print(encode(dict(operation=args.operation, **result)).decode())
    return int(result["first_failure"] is not None)


if __name__ == "__main__":
    sys.exit(main())
