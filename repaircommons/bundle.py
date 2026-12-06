"""Verify report and attestation material before passing it to any index."""
import json
from dataclasses import dataclass

from .attestations import canonical_attestation, attestation_commitment
from .reports import commitment


@dataclass(frozen=True)
class VerifiedBundle:
    report: str
    attestations: tuple[str, ...]


def verify_bundle(report, attestations):
    report_digest = commitment(report)
    seen = set()
    for raw in attestations:
        canonical = canonical_attestation(raw)
        if json.loads(canonical)["report"] != report_digest:
            raise ValueError("attestation refers to a different report")
        key = attestation_commitment(canonical)
        if key in seen:
            raise ValueError("duplicate attestation")
        seen.add(key)
    return VerifiedBundle(report_digest, tuple(sorted(seen)))
