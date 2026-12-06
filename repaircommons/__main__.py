"""Offline reference commands, without invoking or deploying contracts."""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .catalog import search_catalog
from .export import summarize
from .intake import load_bundle
from .problems import classify


def main(argv=None):
    parser = argparse.ArgumentParser(prog="repaircommons")
    parser.add_argument("--json-errors", action="store_true", help="emit machine-readable errors")
    actions = parser.add_subparsers(dest="action", required=True)
    bundle = actions.add_parser("bundle", help="verify an offline evidence directory")
    bundle.add_argument("directory")
    replay = actions.add_parser("replay", help="summarize a verified registry export")
    replay.add_argument("input", type=Path)
    search = actions.add_parser("search", help="search a local fixture catalog")
    search.add_argument("input", type=Path)
    for field in ("model", "revision", "symptom"):
        search.add_argument("--" + field)
    args = parser.parse_args(argv)
    try:
        if args.action == "bundle":
            result = asdict(load_bundle(args.directory))
        elif args.action == "search":
            result = [asdict(row) for row in search_catalog(
                args.input, model=args.model, revision=args.revision, symptom=args.symptom)]
        else:
            with args.input.open("rb") as stream:
                result = summarize(stream)
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, RecursionError) as exc:
        problem = classify(exc)
        print(problem.json() if args.json_errors else f"repaircommons: {problem.message}",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
