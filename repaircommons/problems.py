"""Small, deterministic public error records for CLI integrations."""
from dataclasses import dataclass, asdict
import json


@dataclass(frozen=True)
class Problem:
    code: str
    message: str

    def json(self):
        return json.dumps(asdict(self), sort_keys=True)


def classify(error):
    if isinstance(error, FileNotFoundError):
        return Problem("missing-input", "Input file or directory was not found")
    if isinstance(error, PermissionError):
        return Problem("unreadable-input", "Input cannot be read")
    if isinstance(error, OSError):
        return Problem("input-failure", "Unable to read input")
    if isinstance(error, RecursionError):
        return Problem("invalid-input", "Input exceeded maximum nesting")
    return Problem("invalid-input", "Input does not match the expected evidence format")
