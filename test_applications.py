import pytest

from conftest import assert_error, make_application, make_job, snapshot_all

CHARS_MESSAGE = "応募者番号は半角英字・半角数字・半角ハイフン(-)のみで入力してください。"
LENGTH_MESSAGE = "応募者番号は前後の空白を除いて1〜20文字で入力してください。"


# --- create ---------------------------------------------------------------


def test_new_application_starts_as_applied(client, raw):
    job = make_job(client)
    res = client.post(f"/api/jobs/{job['id']}/applications", json={"applicant_number": "A-001"})
    assert res.status_code == 201
    body = res.json()
    assert body == {
        "id": body["id"],
        "job_id": job["id"],
        "applicant_number": "A-001",
        "status": "applied",
    }
    assert snapshot_all(raw)[1] == [(body["id"], job["id"], "A-001", "applied")]


def test_status_in_request_body_is_ignored(client):
    job = make_job(client)
    res = client.post(
        f"/api/jobs/{job['id']}/applications",
        json={"applicant_number": "A-001", "status": "offer"},
    )
    assert res.status_code == 201
    assert res.json()["status"] == "applied"


def test_number_is_trimmed_and_upper_cased(client):
    job = make_job(client)
    assert make_application(client, job["id"], "  a-001b\t")["applicant_number"] == "A-001B"


def test_duplicate_number_in_same_job_is_409(client, raw):
    job = make_job(client)
    make_application(client, job["id"], "A-001")
    before = snapshot_all(raw)
    res = client.post(f"/api/jobs/{job['id']}/applications", json={"applicant_number": "A-001"})
    assert_error(res, 409, "duplicate_applicant_number")
    assert res.json()["message"] == "この応募者番号はこの求人にすでに登録されています。"
    assert snapshot_all(raw) == before


@pytest.mark.parametrize("second", ["a-001", " A-001 ", "a-001  "])
def test_duplicate_check_ignores_case_and_spaces(client, raw, second):
    job = make_job(client)
    make_application(client, job["id"], "A-001")
    before = snapshot_all(raw)
    res = client.post(f"/api/jobs/{job['id']}/applications", json={"applicant_number": second})
    assert_error(res, 409, "duplicate_applicant_number")
    assert snapshot_all(raw) == before


def test_same_number_in_another_job_is_allowed(client, raw):
    a = make_job(client, "営業")
    b = make_job(client, "経理")
    first = make_application(client, a["id"], "A-001")
    second = make_application(client, b["id"], "a-001")
    assert second["applicant_number"] == "A-001"
    assert second["job_id"] == b["id"]
    assert first["id"] != second["id"]
    assert len(snapshot_all(raw)[1]) == 2


def test_create_under_missing_job_is_404(client, raw):
    make_job(client)
    before = snapshot_all(raw)
    res = client.post("/api/jobs/999/applications", json={"applicant_number": "A-001"})
    assert_error(res, 404, "job_not_found")
    assert snapshot_all(raw) == before


def test_invalid_body_under_missing_job_is_422(client):
    # Documented assumption: the body is validated before the job is looked up.
    res = client.post("/api/jobs/999/applications", json={"applicant_number": "!"})
    assert_error(res, 422, "invalid_applicant_number")


@pytest.mark.parametrize("number", ["1", "-", "A" * 20, "abc-XYZ-0123456789"])
def test_accepts_valid_numbers(client, number):
    make_application(client, make_job(client)["id"], number)


@pytest.mark.parametrize("number", ["", "   ", "　", "A" * 21])
def test_rejects_bad_length(client, raw, number):
    job = make_job(client)
    before = snapshot_all(raw)
    res = client.post(f"/api/jobs/{job['id']}/applications", json={"applicant_number": number})
    assert_error(res, 422, "invalid_applicant_number")
    assert res.json()["message"] == LENGTH_MESSAGE
    assert snapshot_all(raw) == before


@pytest.mark.parametrize(
    "number",
    [
        "Ａ-００１",  # full width letters and digits
        "A－001",  # full width hyphen
        "A‐001",  # unicode hyphen
        "応募001",  # Japanese
        "é001",  # non ASCII letter
        "A 001",  # inner space
        "A_001",  # underscore
    ],
)
def test_rejects_other_characters_with_half_width_message(client, raw, number):
    job = make_job(client)
    before = snapshot_all(raw)
    res = client.post(f"/api/jobs/{job['id']}/applications", json={"applicant_number": number})
    assert_error(res, 422, "invalid_applicant_number")
    assert res.json()["message"] == CHARS_MESSAGE
    assert snapshot_all(raw) == before


@pytest.mark.parametrize("body", [{}, {"applicant_number": None}, {"applicant_number": 1}])
def test_rejects_missing_or_wrong_type(client, body):
    job = make_job(client)
    res = client.post(f"/api/jobs/{job['id']}/applications", json=body)
    assert_error(res, 422, "invalid_applicant_number")


# --- list -----------------------------------------------------------------


def test_list_is_scoped_to_job_and_ordered_by_id(client):
    a = make_job(client, "営業")
    b = make_job(client, "経理")
    a1 = make_application(client, a["id"], "A-002")
    make_application(client, b["id"], "B-001")
    a2 = make_application(client, a["id"], "A-001")
    assert client.get(f"/api/jobs/{a['id']}/applications").json() == [a1, a2]


def test_list_for_job_without_applications_is_empty(client):
    job = make_job(client)
    assert client.get(f"/api/jobs/{job['id']}/applications").json() == []


def test_list_for_missing_job_is_404(client):
    assert_error(client.get("/api/jobs/999/applications"), 404, "job_not_found")
