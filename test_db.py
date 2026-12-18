import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.main import create_app
from conftest import make_job


def test_tables_created_at_startup_on_empty_file(db_path):
    assert not db_path.exists()
    app = create_app(str(db_path))
    app.state.engine.dispose()
    conn = sqlite3.connect(db_path)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()
    assert {"jobs", "applications"} <= tables


def test_restart_keeps_existing_data(db_path):
    app = create_app(str(db_path))
    with TestClient(app) as c:
        job = make_job(c, "営業")
    app.state.engine.dispose()

    app = create_app(str(db_path))
    with TestClient(app) as c:
        assert c.get("/api/jobs").json() == [job]
    app.state.engine.dispose()


@pytest.mark.parametrize("name", ["", "x" * 101])
def test_database_also_rejects_bad_name_length(client, name):
    with client.app.state.engine.connect() as conn:
        with pytest.raises(IntegrityError, match="CHECK"):
            conn.execute(text("INSERT INTO jobs (name) VALUES (:n)"), {"n": name})


def test_foreign_keys_on_for_every_connection(client):
    engine = client.app.state.engine
    connections = [engine.connect() for _ in range(3)]
    try:
        for conn in connections:
            assert conn.execute(text("PRAGMA foreign_keys")).scalar() == 1
    finally:
        for conn in connections:
            conn.close()


def test_database_rejects_application_for_unknown_job(client):
    with client.app.state.engine.connect() as conn:
        with pytest.raises(IntegrityError, match="FOREIGN KEY"):
            conn.execute(
                text("INSERT INTO applications (job_id, applicant_number) VALUES (999, 'A-1')")
            )


def test_database_rejects_duplicate_number_in_same_job(client):
    job = make_job(client)
    with client.app.state.engine.connect() as conn:
        insert = text("INSERT INTO applications (job_id, applicant_number) VALUES (:j, 'A-1')")
        conn.execute(insert, {"j": job["id"]})
        with pytest.raises(IntegrityError, match="UNIQUE"):
            conn.execute(insert, {"j": job["id"]})


def test_database_defaults_to_applied_and_rejects_unknown_status(client):
    job = make_job(client)
    with client.app.state.engine.begin() as conn:
        conn.execute(
            text("INSERT INTO applications (job_id, applicant_number) VALUES (:j, 'A-1')"),
            {"j": job["id"]},
        )
        assert conn.execute(text("SELECT status FROM applications")).scalar() == "applied"
    with client.app.state.engine.connect() as conn:
        with pytest.raises(IntegrityError, match="CHECK"):
            conn.execute(text("UPDATE applications SET status = 'hired'"))
