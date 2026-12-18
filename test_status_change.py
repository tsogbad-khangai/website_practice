"""PATCH /api/applications/{id}. The full 25 pair table is in test_transitions.py."""

import sqlite3

import pytest
from sqlalchemy import event

from conftest import assert_error, make_application, make_job, snapshot_all, stored_status


@pytest.fixture
def application(client):
    return make_application(client, make_job(client)["id"])


def _patch(client, application_id, status):
    return client.patch(f"/api/applications/{application_id}", json={"status": status})


def _set_status(raw, application_id, status):
    raw.execute("UPDATE applications SET status = ? WHERE id = ?", (status, application_id))
    raw.commit()


def test_allowed_change(client, raw, application):
    res = _patch(client, application["id"], "screening")
    assert res.status_code == 200
    assert res.json() == {**application, "status": "screening"}
    assert stored_status(raw, application["id"]) == "screening"


def test_allowed_path_to_offer(client, raw, application):
    for status in ["screening", "interview", "offer"]:
        assert _patch(client, application["id"], status).json()["status"] == status
    assert stored_status(raw, application["id"]) == "offer"


@pytest.mark.parametrize(
    ("current", "new"),
    [
        ("applied", "offer"),  # skipping steps
        ("applied", "applied"),  # same to same
        ("screening", "applied"),  # going back
        ("offer", "rejected"),  # offer is final
        ("rejected", "screening"),  # rejected is final
    ],
)
def test_refused_change_leaves_stored_status_unchanged(client, raw, application, current, new):
    _set_status(raw, application["id"], current)
    before = snapshot_all(raw)

    res = _patch(client, application["id"], new)

    assert_error(res, 409, "invalid_transition")
    assert res.json()["message"] == "このステータス変更はできません。"
    assert stored_status(raw, application["id"]) == current
    assert snapshot_all(raw) == before


@pytest.mark.parametrize("body", [{"status": "hired"}, {"status": "APPLIED"}, {"status": ""},
                                  {"status": 1}, {"status": None}, {}])
def test_unknown_status_value_is_422(client, raw, application, body):
    before = snapshot_all(raw)
    res = client.patch(f"/api/applications/{application['id']}", json=body)
    assert_error(res, 422, "invalid_status")
    assert snapshot_all(raw) == before


def test_missing_application_is_404(client, raw, application):
    before = snapshot_all(raw)
    assert_error(_patch(client, 999, "screening"), 404, "application_not_found")
    assert snapshot_all(raw) == before


def test_status_changed_between_read_and_update_is_409(client, raw, db_path, application):
    """Rule 3: the UPDATE is conditional on the status that was read.

    Another connection changes the row just before our UPDATE runs, so the
    UPDATE matches no row and the request is refused.
    """
    engine = client.app.state.engine

    def change_behind_our_back(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("UPDATE APPLICATIONS"):
            other = sqlite3.connect(db_path)
            other.execute(
                "UPDATE applications SET status = 'rejected' WHERE id = ?", (application["id"],)
            )
            other.commit()
            other.close()

    event.listen(engine, "before_cursor_execute", change_behind_our_back)
    try:
        res = _patch(client, application["id"], "screening")
    finally:
        event.remove(engine, "before_cursor_execute", change_behind_our_back)

    assert_error(res, 409, "invalid_transition")
    assert stored_status(raw, application["id"]) == "rejected"
