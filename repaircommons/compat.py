"""Map a curated, non-identifying subset of community repair records."""
from dataclasses import dataclass

from .models import slug


@dataclass(frozen=True)
class RepairSummary:
    category: str
    disposition: str


_CATEGORY = {"Laptop": "laptop", "Desktop computer": "desktop", "Monitor": "monitor"}
_DISPOSITION = {"Fixed": "reported-fixed", "Repairable": "reported-repairable",
                "End of life": "reported-end-of-life", "Unknown": "unknown"}


def categorize(row):
    """Classify exact known labels without treating source reports as verification."""
    if not isinstance(row, dict):
        raise ValueError("expected a repair record object")
    raw_category, raw_status = row.get("product_category"), row.get("repair_status")
    category = _CATEGORY.get(raw_category, "other") if isinstance(raw_category, str) else "other"
    status = _DISPOSITION.get(raw_status, "unknown") if isinstance(raw_status, str) else "unknown"
    return RepairSummary(slug(category), slug(status))
