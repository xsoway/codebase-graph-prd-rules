"""Mini lead-package dispatch fixture for end-to-end rules verification."""
from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Callable


DEFAULT_NULL_PRIORITY = int(os.getenv("DISPATCH_NULL_PRIORITY_DEFAULT", "0"))
DEDUP_TTL_HOURS = int(os.getenv("DISPATCH_DEDUP_TTL_HOURS", "24"))


@dataclass
class LeadPackage:
    package_id: int
    status: str  # ACTIVE | PAUSED | EXHAUSTED
    is_deleted: int
    daily_quota: int
    sent_today: int
    priority: int | None
    score: float
    created_at: str


def filter_eligible_packages(packages: list[LeadPackage]) -> list[LeadPackage]:
    """Eligibility filter: only ACTIVE, non-deleted packages with remaining daily quota."""
    return [
        pkg
        for pkg in packages
        if pkg.is_deleted == 0
        and pkg.status == "ACTIVE"
        and pkg.sent_today < pkg.daily_quota
    ]


def sort_candidates(packages: list[LeadPackage]) -> list[LeadPackage]:
    """Sort candidates by conversion score descending.  # Deliberate comment-vs-code conflict!"""
    # Actual implementation sorts by priority DESC (None -> DEFAULT_NULL_PRIORITY),
    # then created_at ASC, with NO final unique tie-breaker key.
    return sorted(
        packages,
        key=lambda p: (
            -(p.priority if p.priority is not None else DEFAULT_NULL_PRIORITY),
            p.created_at,
        ),
    )


def dispatch_lead(
    phone_hash: str,
    packages: list[LeadPackage],
    is_duplicate: Callable[[str, int, int], bool],
    push_downstream: Callable[[int, str], bool],
) -> int | None:
    """Run eligibility -> sorting -> runtime dedup/quota/rollback control."""
    eligible = filter_eligible_packages(packages)
    ordered = sort_candidates(eligible)

    for pkg in ordered:
        if is_duplicate(phone_hash, pkg.package_id, DEDUP_TTL_HOURS):
            continue

        # Reserve quota before downstream push; rollback on failure.
        pkg.sent_today += 1
        try:
            ok = push_downstream(pkg.package_id, phone_hash)
        except Exception:
            pkg.sent_today -= 1
            continue

        if not ok:
            pkg.sent_today -= 1
            continue

        if pkg.sent_today >= pkg.daily_quota:
            pkg.status = "EXHAUSTED"
        return pkg.package_id

    return None
