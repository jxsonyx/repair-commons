"""Discover verified report summaries in a shallow offline fixture catalog."""
from pathlib import Path

from .intake import read_file
from .search import search

MAX_REPORTS = 256


def read_catalog(directory):
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("expected a catalog directory")
    reports = []
    for path in root.glob("report-*.json"):
        if path.is_symlink() or not path.is_file():
            raise ValueError("catalog entries must be regular files")
        reports.append(path)
        if len(reports) > MAX_REPORTS:
            raise ValueError("catalog exceeds report limit")
    return tuple(read_file(path) for path in sorted(reports))


def search_catalog(directory, **filters):
    return search(read_catalog(directory), **filters)
