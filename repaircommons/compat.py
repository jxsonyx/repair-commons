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
    category = _CATEGORY.get(row.get("product_category"), "other")
    status = _DISPOSITION.get(row.get("repair_status"), "unknown")
    return RepairSummary(slug(category), slug(status))
