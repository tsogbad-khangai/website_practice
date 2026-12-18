# CLAUDE.md

## What this is
A small job application tracker for a hiring take home task.
The scope is fixed. Do not add features beyond the spec below.

## Stack
- Backend: Python, FastAPI, SQLAlchemy, SQLite. Tests with pytest.
- Frontend: React, TypeScript, Vite.
- One Docker image. A Node stage builds the frontend.
  The Python stage serves /api and the built frontend files.
- One compose service named `app`. The SQLite file lives on a named volume at /data.
- The reviewer uses macOS on Apple Silicon. Development happens in GitHub Codespaces.

## Commands
- Start: `docker compose up` (app at http://localhost:8080)
- Test: `docker compose run --rm app pytest`

## Spec
- Job: id, name. Name is trimmed, 1 to 100 characters. Duplicate names are allowed.
- Application: id, job_id, applicant_number, status.
- applicant_number is trimmed, 1 to 20 characters, letters, digits and hyphen.
- applicant_number is converted to upper case, so a-001 and A-001 are the same.
- applicant_number is unique within one job. The same number may apply to another job.
- A new application starts as `applied`.
- Statuses: applied 応募, screening 書類選考, interview 面接, offer 内定, rejected 不採用.
- Allowed changes: applied -> screening or rejected. screening -> interview or rejected.
  interview -> offer or rejected. offer and rejected are final. Same to same is not allowed.
- Errors: invalid input 422. Missing job or application 404.
  Disallowed status change or duplicate 409.
  Error body: {"code": "...", "message": "Japanese message for the user"}.
- A failed operation changes no data.
- UI text is Japanese. One page. The job view is reachable by URL hash, for example /#/jobs/3.
  An unknown job id shows a not found message. No router library.
- The status control offers all five statuses, so a refused change can be seen on screen.
- Out of scope: login, notifications, interview scheduling, edit, delete, history, paging, search.

## Rules for you
1. The transition table lives in one place in the backend. The frontend never decides what is allowed.
2. Validate in the backend. Enforce uniqueness and foreign keys in the database too.
   Turn on SQLite foreign keys on every connection.
3. Change a status like this: read the stored status, check the rule, then run
   UPDATE ... WHERE id = ? AND status = ?. If no row changed, return 409.
4. Tests use a temporary database file, never the data in /data.
5. In the transition test, write all 25 expected pairs by hand. Do not import the table from app code.
6. Must run on linux/arm64. Official images only. No `platform:` key. Python image is slim, not alpine.
7. No shell scripts. All files use LF line endings.
8. Publish only port 8080. No .env file is needed to start.
9. Create the tables at startup if they do not exist. No migration tool.
10. The frontend calls the API with relative URLs such as /api/jobs. Never hard code a host name.
11. Pin dependency versions. Check current official docs when unsure of an API.
12. Work in small steps. After each step, say what you verified and what you did not.
13. Do not commit. I review the diff and commit myself.
14. Ask before adding a dependency or anything outside the spec.
