"""Build a report-specific timeline from replayed events for explainability."""
from dataclasses import dataclass

from .models import digest
from .projection import Projection, apply


@dataclass(frozen=True)
class TimelineEntry:
    ledger: int
    index: int
    kind: str
    issuer: str
    outcome: str | None = None


def timeline(events, report_key):
    report_key = digest(report_key, "report")
    state = Projection()
    entries = []
    for event in events:
        apply(state, event)
        if event.get("report") == report_key:
            entries.append(TimelineEntry(*state.last, event["kind"], event["issuer"],
                                         event.get("outcome")))
    return tuple(entries)
