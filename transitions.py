"""Statuses and allowed status changes. The only place this rule lives.

Pure Python: no database access, no I/O.
"""

STATUSES = ("applied", "screening", "interview", "offer", "rejected")

INITIAL_STATUS = "applied"

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "applied": frozenset({"screening", "rejected"}),
    "screening": frozenset({"interview", "rejected"}),
    "interview": frozenset({"offer", "rejected"}),
    "offer": frozenset(),
    "rejected": frozenset(),
}


def can_transition(current: str, new: str) -> bool:
    """True if a stored status `current` may change to `new`.

    Same to same is never allowed. Unknown statuses are never allowed.
    """
    return new in ALLOWED_TRANSITIONS.get(current, frozenset())
