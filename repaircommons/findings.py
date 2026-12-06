"""Machine-readable witness evidence with publisher and outcome separated."""
from dataclasses import dataclass

from .models import digest
from .projection import Projection


@dataclass(frozen=True, order=True)
class Finding:
    issuer: str
    outcome: str
    evidence: str
    issuer_active: bool


def findings(state: Projection, report_key: str):
    report_key = digest(report_key, "report")
    return tuple(sorted(
        Finding(issuer, verdict, evidence, issuer in state.issuers)
        for (report, issuer), (verdict, evidence) in state.claims.items()
        if report == report_key
    ))
