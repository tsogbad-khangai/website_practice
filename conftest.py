import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(autouse=True)
def _no_real_database(monkeypatch, tmp_path):
    # If any code falls back to the env/default path, it lands in tmp, never /data.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "fallback.db"))


@pytest.fixture
def db_path(tmp_path) -> Path:
    path = tmp_path / "test.db"
    assert not str(path.resolve()).startswith("/data"), "tests must not use /data"
    return path


@pytest.fixture
def client(db_path):
    app = create_app(str(db_path), static_dir=db_path.parent / "no-static")
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.state.engine.dispose()


@pytest.fixture
def raw(client, db_path):
    """A plain sqlite3 connection to the test database, for setup and inspection."""
    conn = sqlite3.connect(db_path)
    yield conn
    conn.close()


def snapshot(conn: sqlite3.Connection) -> list[tuple]:
    return conn.execute("SELECT * FROM jobs ORDER BY id").fetchall()


def snapshot_all(conn: sqlite3.Connection) -> tuple[list[tuple], list[tuple]]:
    jobs = conn.execute("SELECT * FROM jobs ORDER BY id").fetchall()
    apps = conn.execute("SELECT * FROM applications ORDER BY id").fetchall()
    return jobs, apps


def stored_status(conn: sqlite3.Connection, application_id: int) -> str:
    row = conn.execute("SELECT status FROM applications WHERE id = ?", (application_id,))
    return row.fetchone()[0]


def make_job(client, name="エンジニア") -> dict:
    res = client.post("/api/jobs", json={"name": name})
    assert res.status_code == 201, res.text
    return res.json()


def make_application(client, job_id: int, number="A-001") -> dict:
    res = client.post(f"/api/jobs/{job_id}/applications", json={"applicant_number": number})
    assert res.status_code == 201, res.text
    return res.json()


def assert_error(res, status_code: int, code: str) -> None:
    assert res.status_code == status_code, res.text
    body = res.json()
    assert set(body) == {"code", "message"}
    assert body["code"] == code
    assert isinstance(body["message"], str) and body["message"]
