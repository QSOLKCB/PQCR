"""PQCR-200. Verify the profile registry or probe an explicit archive profile."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqcr import profiles, probe
from pqcr.excavation import CheckError
from pqcr.receipt import canonical


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    check = actions.add_parser("check", help="offline admission and fixture check")
    check.add_argument("--directory", type=Path, default=ROOT / "profiles")
    for action in ("show", "probe"):
        actions.add_parser(action).add_argument("profile", choices=profiles.SOURCE)
    args = parser.parse_args()
    try:
        records = profiles.registry(getattr(args, "directory", ROOT / "profiles"))
        if args.action == "check":
            print(json.dumps(profiles.summary(records), indent=2))
        elif args.action == "show":
            sys.stdout.buffer.write(canonical(records[args.profile][0]))
        else:
            result = probe.run(*records[args.profile])
            sys.stdout.buffer.write(canonical(result))
            return int(result["status"] != "MATCH")
        return 0
    except CheckError as error:
        parser.exit(1, f"PQCR-200 failed: {error}\n")
    except OSError:
        parser.exit(1, "PQCR-200 failed: local file operation failed\n")


if __name__ == "__main__":
    sys.exit(main())
