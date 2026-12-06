"""Portable checks with a clear distinction between unsigned and verified data."""
from dataclasses import dataclass

from .bundle import VerifiedBundle
from .projection import Projection


@dataclass(frozen=True)
class Reconciliation:
    published: bool
    withdrawn: bool
    anchored: tuple[str, ...]
    unavailable: tuple[str, ...]
    unanchored: tuple[str, ...]


def reconcile(state: Projection, bundle: VerifiedBundle):
    report = state.reports.get(bundle.report)
    expected = {evidence for (report_id, _), (_, evidence) in state.claims.items()
                if report_id == bundle.report}
    supplied = set(bundle.attestations)
    return Reconciliation(
        report is not None,
        bool(report and report.withdrawn),
        tuple(sorted(expected & supplied)),
        tuple(sorted(expected - supplied)),
        tuple(sorted(supplied - expected)),
    )
