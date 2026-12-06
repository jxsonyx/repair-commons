"""Compare verified evidence sets without choosing which claim to trust."""
from dataclasses import dataclass

from .bundle import VerifiedBundle


@dataclass(frozen=True)
class BundleDiff:
    added: tuple[str, ...]
    removed: tuple[str, ...]
    retained: tuple[str, ...]


def compare(previous: VerifiedBundle, current: VerifiedBundle):
    if previous.report != current.report:
        raise ValueError("bundle reports differ")
    old, new = set(previous.attestations), set(current.attestations)
    return BundleDiff(tuple(sorted(new - old)), tuple(sorted(old - new)), tuple(sorted(old & new)))
