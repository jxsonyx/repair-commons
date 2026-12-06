"""Strict fields shared across the offline evidence formats."""
import re

_DIGEST = re.compile(r"[0-9a-f]{64}")
_SLUG = re.compile(r"[a-z0-9]+(?:[-.][a-z0-9]+)*")
_OUTCOMES = frozenset({"reproduced", "refuted", "inconclusive"})


def digest(value, field="digest"):
    if not isinstance(value, str) or not _DIGEST.fullmatch(value) or value == "0" * 64:
        raise ValueError(f"{field}: expected a nonzero SHA-256 digest")
    return value


def slug(value, field="identifier"):
    if not isinstance(value, str) or len(value) > 96 or not _SLUG.fullmatch(value):
        raise ValueError(f"{field}: expected a bounded ASCII slug")
    return value


def outcome(value):
    if not isinstance(value, str) or value not in _OUTCOMES:
        raise ValueError("invalid attestation outcome")
    return value
