"""Offline reference commands, without invoking or deploying contracts."""
import argparse
import json
import sys
from dataclasses import asdict

from .intake import load_bundle


def main(argv=None):
    parser = argparse.ArgumentParser(prog="repaircommons")
    actions = parser.add_subparsers(dest="action", required=True)
    bundle = actions.add_parser("bundle", help="verify an offline evidence directory")
    bundle.add_argument("directory")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(asdict(load_bundle(args.directory)), sort_keys=True))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"repaircommons: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
