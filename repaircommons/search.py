"""Read-only filtering over a caller-provided, already verified report set."""
import json
from dataclasses import dataclass

from .models import slug
from .reports import canonical_report, commitment


@dataclass(frozen=True, order=True)
class Summary:
    model: str
    revision: str
    symptom: str
    digest: str


def search(reports, *, model=None, revision=None, symptom=None):
    terms = {key: slug(value, key) for key, value in
             (("model", model), ("revision", revision), ("symptom", symptom))
             if value is not None}
    matches = set()
    for raw in reports:
        obj = json.loads(canonical_report(raw))
        if all(obj[key] == value for key, value in terms.items()):
            matches.add(Summary(obj["model"], obj["revision"], obj["symptom"], commitment(raw)))
    return tuple(sorted(matches))
