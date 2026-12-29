"""Run PQCR from a checkout without installing the project."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr.excavation import DONORS, CheckError, check_sample, check_source, register
from pqcr.plan import matrix


def main():
    parser = argparse.ArgumentParser(description="PQCR-000A offline preparation")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check the plan, register and public sample")
    commands.add_parser("matrix", help="print the planned PQCR-001 rows as JSON")
    commands.add_parser("donors", help="print the verified donor register")
    source = commands.add_parser("verify-source", help="compare selected local donor files")
    source.add_argument("name", choices=DONORS)
    source.add_argument("directory", type=Path)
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
            if args.command == "matrix":
                print(json.dumps(matrix(), indent=2))
            else:
                files = sum(len(d["files"]) for d in data["donors"])
                print(f"PQCR-000A OK | plan preserved | {len(DONORS)} donors | "
                      f"{files} file pins | sample verified | no providers run")
    except CheckError as error:
        parser.exit(1, f"check failed: {error}\n")
    except OSError:
        parser.exit(1, "check failed: cannot read local inventory\n")


if __name__ == "__main__":
    main()
