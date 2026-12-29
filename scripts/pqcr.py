"""Run PQCR from a checkout without installing the project."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr.excavation import DONORS, CheckError, check_sample, check_source, register
from pqcr.plan import matrix
from pqcr import archive, glass, ledger, qualification


def main():
    parser = argparse.ArgumentParser(description="PQCR offline research laboratory")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check the plan, register and public sample")
    commands.add_parser("matrix", help="print the planned PQCR-001 rows as JSON")
    commands.add_parser("donors", help="print the verified donor register")
    source = commands.add_parser("verify-source", help="compare selected local donor files")
    source.add_argument("name", choices=DONORS)
    source.add_argument("directory", type=Path)
    receipts = commands.add_parser("ledger", help="synthetic receipts only")
    actions = receipts.add_subparsers(dest="action", required=True)
    add = actions.add_parser("add", help="record an attempt in an existing directory")
    add.add_argument("directory", type=Path)
    add.add_argument("attempt", type=Path)
    verify = actions.add_parser("verify", help="recompute a receipt and its correction history")
    verify.add_argument("directory", type=Path)
    verify.add_argument("identity")
    lab = commands.add_parser("glass", help="synthetic protocol and 1,000-cycle qualification")
    modes = lab.add_subparsers(dest="mode", required=True)
    trace = modes.add_parser("trace", help="print a synthetic attempt with stage diagnostics")
    trace.add_argument("scenario", choices=qualification.SCENARIOS)
    modes.add_parser("qualify", help="create a new evidence directory").add_argument("directory", type=Path)
    modes.add_parser("replay", help="recheck an existing qualification").add_argument("directory", type=Path)
    signed = commands.add_parser("archive", help="real ML-DSA-65 study (archive extra)")
    operations = signed.add_subparsers(dest="operation", required=True)
    operations.add_parser("run", help="create a new public study").add_argument("directory", type=Path)
    review = operations.add_parser("replay", help="verify public bundles against separate pins")
    review.add_argument("directory", type=Path)
    review.add_argument("--pins", required=True, type=Path)
    args = parser.parse_args()
    try:
        data = register(ROOT)
        if args.command == "verify-source":
            donor = data["donors"][DONORS.index(args.name)]
            count = check_source(args.directory, donor)
            print(f"{args.name} {donor['commit']} matched {count} selected files")
        elif args.command == "donors":
            print(json.dumps(data, indent=2))
        else:
            check_sample(ROOT)
            if args.command == "archive":
                report = archive.execute(args.directory, getattr(args, "pins", None))
                print(json.dumps(report, indent=2))
            elif args.command == "glass":
                if args.mode == "trace":
                    attempt, stages = glass.attempt("preview-" + args.scenario, args.scenario,
                                                    diagnostics=True)
                    report = {"scope": "SYNTHETIC", "attempt": attempt, "stages": stages}
                elif args.mode == "qualify":
                    if args.directory.resolve().is_relative_to(ROOT / "studies"):
                        raise CheckError("keep qualification outside studies")
                    report = qualification.qualify(args.directory)
                else:
                    report = qualification.replay(args.directory)
                print(json.dumps(report, indent=2))
            elif args.command == "ledger":
                if args.action == "add":
                    if args.directory.resolve().is_relative_to(ROOT / "studies"):
                        raise CheckError("keep the ledger outside studies")
                    print(ledger.add(args.directory, ledger.read_file(args.attempt)))
                else:
                    print(json.dumps(ledger.replay(args.directory, args.identity), indent=2))
            elif args.command == "matrix":
                print(json.dumps(matrix(), indent=2))
            else:
                files = sum(len(d["files"]) for d in data["donors"])
                print(f"PQCR-000A OK | plan preserved | {len(DONORS)} donors | "
                      f"{files} file pins | sample verified | no providers run")
    except CheckError as error:
        parser.exit(1, f"check failed: {error}\n")
    except OSError:
        parser.exit(1, "check failed: local file operation failed\n")


if __name__ == "__main__":
    main()
