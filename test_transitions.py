"""Unit test of the transition rule.

The expected table is written out by hand on purpose (CLAUDE.md rule 5).
Only the function under test is imported, never the app's table.
"""

import pytest

from app.transitions import can_transition

# (from, to, allowed) for all 5 x 5 = 25 pairs.
EXPECTED = [
    ("applied", "applied", False),
    ("applied", "screening", True),
    ("applied", "interview", False),
    ("applied", "offer", False),
    ("applied", "rejected", True),
    ("screening", "applied", False),
    ("screening", "screening", False),
    ("screening", "interview", True),
    ("screening", "offer", False),
    ("screening", "rejected", True),
    ("interview", "applied", False),
    ("interview", "screening", False),
    ("interview", "interview", False),
    ("interview", "offer", True),
    ("interview", "rejected", True),
    ("offer", "applied", False),
    ("offer", "screening", False),
    ("offer", "interview", False),
    ("offer", "offer", False),
    ("offer", "rejected", False),
    ("rejected", "applied", False),
    ("rejected", "screening", False),
    ("rejected", "interview", False),
    ("rejected", "offer", False),
    ("rejected", "rejected", False),
]


def test_expected_table_covers_all_25_pairs():
    statuses = ["applied", "screening", "interview", "offer", "rejected"]
    pairs = [(a, b) for a, b, _ in EXPECTED]
    assert len(pairs) == 25
    assert set(pairs) == {(a, b) for a in statuses for b in statuses}


@pytest.mark.parametrize(("current", "new", "allowed"), EXPECTED)
def test_transition(current, new, allowed):
    assert can_transition(current, new) is allowed


@pytest.mark.parametrize(
    ("current", "new"),
    [("hired", "applied"), ("applied", "hired"), ("APPLIED", "screening"), ("applied", "")],
)
def test_unknown_status_is_never_allowed(current, new):
    assert can_transition(current, new) is False
