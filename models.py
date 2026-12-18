from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .transitions import INITIAL_STATUS, STATUSES

_status_list = ", ".join(f"'{s}'" for s in STATUSES)


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("length(name) BETWEEN 1 AND 100", name="ck_jobs_name_length"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        # applicant_number is stored upper case, so this also makes a-001 and A-001 clash.
        UniqueConstraint("job_id", "applicant_number", name="uq_applications_job_number"),
        CheckConstraint(
            "length(applicant_number) BETWEEN 1 AND 20",
            name="ck_applications_number_length",
        ),
        CheckConstraint(f"status IN ({_status_list})", name="ck_applications_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False)
    applicant_number: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=INITIAL_STATUS, server_default=INITIAL_STATUS
    )
