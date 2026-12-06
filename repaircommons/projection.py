"""Pure local replay for a normalized, already-authenticated registry export."""
from dataclasses import dataclass, field

from .models import digest, outcome, slug


@dataclass(frozen=True)
class Publication:
    publisher: str
    ledger: int
    withdrawn: bool = False


@dataclass
class Projection:
    issuers: set[str] = field(default_factory=set)
    reports: dict[str, Publication] = field(default_factory=dict)
    claims: dict[tuple[str, str], tuple[str, str]] = field(default_factory=dict)
    last: tuple[int, int] = (-1, -1)


def cursor(event):
    position = event.get("ledger"), event.get("index")
    if any(type(n) is not int or not 0 <= n <= 2**32 - 1 for n in position):
        raise ValueError("invalid ledger position")
    return position


def present(columns, event):
    if event.keys() != set(columns) | {"ledger", "index", "kind"}:
        raise ValueError("invalid fields for event")


def enrollment(state, event):
    present(("issuer", "active"), event)
    issuer = slug(event["issuer"], "issuer")
    if type(event["active"]) is not bool:
        raise ValueError("active must be a boolean")
    if event["active"]:
        state.issuers.add(issuer)
    else:
        state.issuers.discard(issuer)


def publication(state, event):
    present(("issuer", "report"), event)
    issuer = slug(event["issuer"], "issuer")
    key = digest(event["report"], "report")
    if issuer not in state.issuers:
        raise ValueError("issuer is not enrolled")
    if key in state.reports:
        raise ValueError("duplicate report")
    state.reports[key] = Publication(issuer, event["ledger"])


def withdrawal(state, event):
    present(("issuer", "report"), event)
    issuer = slug(event["issuer"], "issuer")
    key = digest(event["report"], "report")
    report = state.reports.get(key)
    if report is None:
        raise ValueError("unknown report")
    if issuer != report.publisher or report.withdrawn:
        raise ValueError("withdrawal not allowed")
    state.reports[key] = Publication(issuer, report.ledger, True)


def observation(state, event):
    present(("issuer", "report", "outcome", "evidence"), event)
    issuer = slug(event["issuer"], "issuer")
    key = digest(event["report"], "report")
    evidence = digest(event["evidence"], "evidence")
    verdict = outcome(event["outcome"])
    report = state.reports.get(key)
    if issuer not in state.issuers:
        raise ValueError("issuer is not enrolled")
    if report is None or report.withdrawn:
        raise ValueError("report is not active")
    if issuer == report.publisher:
        raise ValueError("self attestation not allowed")
    if (key, issuer) in state.claims:
        raise ValueError("duplicate claim")
    state.claims[(key, issuer)] = (verdict, evidence)


def apply(state, event):
    if not isinstance(event, dict):
        raise ValueError("event must be an object")
    position = cursor(event)
    if position <= state.last:
        raise ValueError("ledger position did not advance")
    kind = event.get("kind")
    handlers = {
        "issuer": enrollment, "publish": publication,
        "withdraw": withdrawal, "attest": observation,
    }
    if not isinstance(kind, str) or kind not in handlers:
        raise ValueError("unknown event kind")
    handlers[kind](state, event)
    state.last = position


def replay(events):
    state = Projection()
    for event in events:
        apply(state, event)
    return state
