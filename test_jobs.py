import pytest

from conftest import assert_error, make_job, snapshot

NAME_MESSAGE = "求人名は前後の空白を除いて1〜100文字で入力してください。"


# --- create ---------------------------------------------------------------


def test_create_job_returns_201_with_id_and_name(client, raw):
    res = client.post("/api/jobs", json={"name": "エンジニア"})
    assert res.status_code == 201
    body = res.json()
    assert body == {"id": body["id"], "name": "エンジニア"}
    assert isinstance(body["id"], int)
    assert snapshot(raw) == [(body["id"], "エンジニア")]


@pytest.mark.parametrize(
    ("sent", "stored"),
    [
        ("  営業  ", "営業"),
        ("\t営業\n", "営業"),
        ("　営業　", "営業"),  # full width spaces are trimmed too
        ("営業 事務", "営業 事務"),  # inner spaces are kept
    ],
)
def test_create_job_trims_name(client, raw, sent, stored):
    job = make_job(client, sent)
    assert job["name"] == stored
    assert snapshot(raw) == [(job["id"], stored)]


@pytest.mark.parametrize(
    "name",
    [
        "a",  # 1 character
        "x" * 100,  # 100 characters
        "あ" * 100,  # 100 multibyte characters: length counts characters, not bytes
        "  " + "x" * 100 + "  ",  # 100 after trimming
    ],
)
def test_create_job_accepts_length_limits(client, name):
    assert client.post("/api/jobs", json={"name": name}).status_code == 201


@pytest.mark.parametrize(
    "name",
    [
        "",  # empty
        "   ",  # spaces only
        "　",  # full width space only
        "\t\n",  # other whitespace only
        "x" * 101,  # 101 characters
        "あ" * 101,  # 101 multibyte characters
    ],
)
def test_create_job_rejects_bad_length(client, name):
    res = client.post("/api/jobs", json={"name": name})
    assert_error(res, 422, "invalid_name")
    assert res.json()["message"] == NAME_MESSAGE


@pytest.mark.parametrize(
    "body",
    [
        {},  # missing
        {"name": None},
        {"name": 123},
        {"name": True},
        {"name": ["営業"]},
        {"name": {"ja": "営業"}},
    ],
)
def test_create_job_rejects_missing_or_wrong_type(client, body):
    assert_error(client.post("/api/jobs", json=body), 422, "invalid_name")


@pytest.mark.parametrize("payload", ["not json", "[]", "null", '"営業"', ""])
def test_create_job_rejects_body_that_is_not_an_object(client, payload):
    res = client.post("/api/jobs", content=payload, headers={"content-type": "application/json"})
    assert_error(res, 422, "invalid_input")


def test_create_job_ignores_extra_fields(client, raw):
    res = client.post("/api/jobs", json={"name": "営業", "id": 999, "extra": True})
    assert res.status_code == 201
    body = res.json()
    assert body["name"] == "営業"
    assert body["id"] != 999
    assert snapshot(raw) == [(body["id"], "営業")]


def test_duplicate_job_names_are_allowed(client, raw):
    a = make_job(client, "営業")
    b = make_job(client, " 営業 ")
    assert a["id"] != b["id"]
    assert snapshot(raw) == [(a["id"], "営業"), (b["id"], "営業")]


# --- refused requests change nothing --------------------------------------


@pytest.mark.parametrize(
    ("method", "path", "kwargs", "status", "code"),
    [
        ("post", "/api/jobs", {"json": {"name": ""}}, 422, "invalid_name"),
        ("post", "/api/jobs", {"json": {"name": "x" * 101}}, 422, "invalid_name"),
        ("post", "/api/jobs", {"json": {"name": 1}}, 422, "invalid_name"),
        ("post", "/api/jobs", {"json": {}}, 422, "invalid_name"),
        ("post", "/api/jobs", {"content": "oops"}, 422, "invalid_input"),
        ("get", "/api/jobs/999", {}, 404, "job_not_found"),
        ("get", "/api/jobs/abc", {}, 422, "invalid_input"),
        ("put", "/api/jobs", {"json": {"name": "営業"}}, 405, "method_not_allowed"),
    ],
)
def test_refused_request_leaves_database_unchanged(client, raw, method, path, kwargs, status, code):
    make_job(client, "営業")
    make_job(client, "経理")
    before = snapshot(raw)

    res = getattr(client, method)(path, **kwargs)

    assert_error(res, status, code)
    assert snapshot(raw) == before
    # And the next successful create still works normally.
    after = make_job(client, "人事")
    assert snapshot(raw) == before + [(after["id"], "人事")]


# --- list -----------------------------------------------------------------


def test_list_jobs_empty(client):
    res = client.get("/api/jobs")
    assert res.status_code == 200
    assert res.json() == []


def test_list_jobs_ordered_by_id_ascending(client):
    a = make_job(client, "営業")
    b = make_job(client, "経理")
    c = make_job(client, "営業")
    assert client.get("/api/jobs").json() == [a, b, c]
    assert a["id"] < b["id"] < c["id"]


# --- get one --------------------------------------------------------------


def test_get_job(client):
    make_job(client, "営業")
    job = make_job(client, "経理")
    res = client.get(f"/api/jobs/{job['id']}")
    assert res.status_code == 200
    assert res.json() == job


@pytest.mark.parametrize("job_id", ["1", "999", "9223372036854775807"])
def test_get_missing_job_is_404(client, job_id):
    res = client.get(f"/api/jobs/{job_id}")
    assert_error(res, 404, "job_not_found")
    assert res.json()["message"] == "求人が見つかりません。"


@pytest.mark.parametrize("job_id", ["abc", "0", "-1", "1.5", "9223372036854775808"])
def test_get_job_with_invalid_id_is_422(client, job_id):
    assert_error(client.get(f"/api/jobs/{job_id}"), 422, "invalid_input")


# --- error body for paths that do not exist -------------------------------


def test_unknown_api_path_uses_error_body(client):
    assert_error(client.get("/api/nothing"), 404, "not_found")
    assert_error(client.delete("/api/jobs/1"), 405, "method_not_allowed")
