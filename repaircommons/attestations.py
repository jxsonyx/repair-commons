"""Validate and hash independently produced research observations."""
import hashlib
import json

from repairctl import strict_object
from .models import digest, outcome, slug

SCHEMA = "repair-commons/attestation-v0"
FIELDS = {"schema", "report", "observation", "outcome", "method"}
LIMIT = 4096


def canonical_attestation(raw):
    if len(raw) > LIMIT:
        raise ValueError("attestation exceeds the byte limit")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
    if not isinstance(data, dict) or data.keys() != FIELDS:
        raise ValueError("invalid attestation fields")
    if data["schema"] != SCHEMA:
        raise ValueError("unsupported attestation schema")
    digest(data["report"], "report")
    outcome(data["outcome"])
    slug(data["method"], "method")
    slug(data["observation"], "observation")
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def attestation_commitment(raw):
    return hashlib.sha256(canonical_attestation(raw)).hexdigest()
