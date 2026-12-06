"""Load a small local evidence bundle under an explicit file budget."""
from pathlib import Path

from .bundle import verify_bundle

MAX_BYTES = 4096
MAX_ATTESTATIONS = 128


def read_file(path):
    with path.open("rb") as stream:
        payload = stream.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError(f"evidence file exceeds byte limit: {path.name}")
    return payload


def load_bundle(directory):
    root = Path(directory).resolve(strict=True)
    report = root / "report.json"
    matches = []
    if not report.is_file() or report.is_symlink():
        raise ValueError("expected a regular report.json")
    for path in root.glob("attestation-*.json"):
        if path.is_symlink() or not path.is_file():
            raise ValueError("attestations must be regular files")
        matches.append(path)
        if len(matches) > MAX_ATTESTATIONS:
            raise ValueError("too many attestations")
    return verify_bundle(read_file(report), (read_file(path) for path in sorted(matches)))
