"""Deterministic fingerprints for distributing verified demo bundles."""
import hashlib
import json

from .bundle import VerifiedBundle
from .models import digest

SCHEMA = "repair-commons/bundle-v0"


def manifest(bundle: VerifiedBundle):
    report = digest(bundle.report, "report")
    attestations = sorted(digest(value, "attestation") for value in bundle.attestations)
    if len(set(attestations)) != len(attestations):
        raise ValueError("duplicate attestation in manifest")
    return json.dumps(
        dict(schema=SCHEMA, report=report, attestations=attestations),
        sort_keys=True, separators=(",", ":"),
    ).encode()


def fingerprint(bundle: VerifiedBundle):
    return hashlib.sha256(manifest(bundle)).hexdigest()
