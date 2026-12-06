"""Bounded readers and stable summaries for offline registry projections."""
import json

from repairctl import strict_object
from .projection import replay

MAX_LINES = 10000
MAX_LINE_BYTES = 4096


def read_events(stream):
    count = 0
    while True:
        raw = stream.readline(MAX_LINE_BYTES + 1)
        if not raw:
            return
        count += 1
        if count > MAX_LINES or len(raw) > MAX_LINE_BYTES:
            raise ValueError(f"line {count}: event input exceeds limit")
        try:
            yield json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"line {count}: invalid JSON event") from exc


def summarize(stream):
    state = replay(read_events(stream))
    return {
        "last": list(state.last) if state.last != (-1, -1) else None,
        "issuers": len(state.issuers),
        "reports": len(state.reports),
        "withdrawn": sum(report.withdrawn for report in state.reports.values()),
        "claims": len(state.claims),
    }
