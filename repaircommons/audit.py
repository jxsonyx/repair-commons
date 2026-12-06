"""Reveal disagreement and missing evidence without assigning a trust score."""
from collections import Counter
from dataclasses import dataclass

from .models import digest
from .projection import Projection


@dataclass(frozen=True)
class ReportAudit:
    withdrawn: bool
    reproduced: int
    refuted: int
    inconclusive: int
    issuer_active: bool

    @property
    def disputed(self):
        return self.reproduced > 0 and self.refuted > 0


def report_audit(state: Projection, key: str):
    key = digest(key, "report")
    report = state.reports.get(key)
    if report is None:
        return None
    counts = Counter(outcome for (report_id, _), (outcome, _) in state.claims.items()
                     if report_id == key)
    return ReportAudit(report.withdrawn, counts["reproduced"], counts["refuted"],
                       counts["inconclusive"], report.publisher in state.issuers)
