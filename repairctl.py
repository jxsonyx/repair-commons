"""Repair Commons v0 envelope validator and commitment CLI."""
import argparse
import hashlib
import hmac
import json
import re
import sys
from pathlib import Path

FIELDS = frozenset(("schema", "model", "revision", "symptom", "procedure"))
SLUG = re.compile(r"[a-z0-9]+(?:[-.][a-z0-9]+)*", re.ASCII)
HEX = re.compile(r"[a-f0-9]{64}", re.ASCII)
MAX_BYTES = 4096


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def canonical_report(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("report exceeds byte limit")
    report = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
    if not isinstance(report, dict) or report.keys() != FIELDS:
        raise ValueError("report must have exactly the five v0 fields")
    if report["schema"] != "repair-commons/report-v0":
        raise ValueError("unsupported schema")
    for field in FIELDS - {"schema"}:
        value = report[field]
        if not isinstance(value, str) or len(value) > 96 or not SLUG.fullmatch(value):
            raise ValueError(f"{field} must be a 1–96 character ASCII slug")
    return json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")


def commitment(raw):
    return hashlib.sha256(canonical_report(raw)).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    hasher = sub.add_parser("hash", help="print the report commitment")
    hasher.add_argument("report", type=Path)
    verifier = sub.add_parser("verify", help="check the report against a commitment")
    verifier.add_argument("report", type=Path)
    verifier.add_argument("digest")
    args = parser.parse_args(argv)
    try:
        with args.report.open("rb") as source:
            digest = commitment(source.read(MAX_BYTES + 1))
        if args.command == "hash":
            print(digest)
        else:
            if not HEX.fullmatch(args.digest):
                raise ValueError("digest must be 64 lowercase hexadecimal characters")
            if not hmac.compare_digest(digest, args.digest):
                print("commitment mismatch", file=sys.stderr)
                return 1
            print("commitment verified")
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"repairctl: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
