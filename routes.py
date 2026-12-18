from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .errors import (
    MSG_APPLICATION_NOT_FOUND,
    MSG_DUPLICATE_APPLICANT_NUMBER,
    MSG_INVALID_TRANSITION,
    MSG_JOB_NOT_FOUND,
    ApiError,
)
from .models import Application, Job
from .schemas import ApplicationCreate, ApplicationOut, JobCreate, JobOut, StatusChange
from .transitions import INITIAL_STATUS, can_transition

router = APIRouter(prefix="/api")

# SQLite integers are signed 64 bit; larger ids would overflow instead of returning 404.
Id = Annotated[int, Path(ge=1, le=2**63 - 1)]


def get_session(request: Request) -> Iterator[Session]:
    # Nothing is committed unless a handler calls commit(); closing rolls back the rest.
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def _job_not_found() -> ApiError:
    return ApiError(404, "job_not_found", MSG_JOB_NOT_FOUND)


def _duplicate_number() -> ApiError:
    return ApiError(409, "duplicate_applicant_number", MSG_DUPLICATE_APPLICANT_NUMBER)


def _invalid_transition() -> ApiError:
    return ApiError(409, "invalid_transition", MSG_INVALID_TRANSITION)


def _require_job(session: Session, job_id: int) -> Job:
    job = session.get(Job, job_id)
    if job is None:
        raise _job_not_found()
    return job


def _job_out(job: Job) -> JobOut:
    return JobOut(id=job.id, name=job.name)


def _application_out(app: Application) -> ApplicationOut:
    return ApplicationOut(
        id=app.id, job_id=app.job_id, applicant_number=app.applicant_number, status=app.status
    )


# --- jobs -----------------------------------------------------------------


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(session: SessionDep) -> list[JobOut]:
    return [_job_out(j) for j in session.scalars(select(Job).order_by(Job.id))]


@router.post("/jobs", status_code=201, response_model=JobOut)
def create_job(body: JobCreate, session: SessionDep) -> JobOut:
    job = Job(name=body.name)
    session.add(job)
    session.commit()
    return _job_out(job)


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: Id, session: SessionDep) -> JobOut:
    return _job_out(_require_job(session, job_id))


# --- applications ---------------------------------------------------------


@router.get("/jobs/{job_id}/applications", response_model=list[ApplicationOut])
def list_applications(job_id: Id, session: SessionDep) -> list[ApplicationOut]:
    _require_job(session, job_id)
    apps = session.scalars(
        select(Application).where(Application.job_id == job_id).order_by(Application.id)
    )
    return [_application_out(a) for a in apps]


@router.post("/jobs/{job_id}/applications", status_code=201, response_model=ApplicationOut)
def create_application(job_id: Id, body: ApplicationCreate, session: SessionDep) -> ApplicationOut:
    _require_job(session, job_id)
    exists = session.scalar(
        select(Application.id).where(
            Application.job_id == job_id, Application.applicant_number == body.applicant_number
        )
    )
    if exists is not None:
        raise _duplicate_number()

    app = Application(job_id=job_id, applicant_number=body.applicant_number, status=INITIAL_STATUS)
    session.add(app)
    try:
        session.commit()
    except IntegrityError as exc:
        # The database constraints are the final word, e.g. for two requests at once.
        session.rollback()
        detail = str(exc.orig)
        if "UNIQUE" in detail:
            raise _duplicate_number() from exc
        if "FOREIGN KEY" in detail:
            raise _job_not_found() from exc
        raise
    return _application_out(app)


@router.patch("/applications/{application_id}", response_model=ApplicationOut)
def change_status(application_id: Id, body: StatusChange, session: SessionDep) -> ApplicationOut:
    # CLAUDE.md rule 3.
    # 1. Read the stored status.
    current = session.scalar(select(Application.status).where(Application.id == application_id))
    if current is None:
        raise ApiError(404, "application_not_found", MSG_APPLICATION_NOT_FOUND)

    # 2. Check the rule.
    if not can_transition(current, body.status):
        raise _invalid_transition()

    # 3. Update only if the status is still the one we read. No row changed means
    #    someone else changed it in between: refuse with 409.
    result = session.execute(
        update(Application)
        .where(Application.id == application_id, Application.status == current)
        .values(status=body.status)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        session.rollback()
        raise _invalid_transition()
    session.commit()

    return _application_out(session.get(Application, application_id))
