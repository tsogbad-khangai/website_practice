import re
from typing import Any

from pydantic import BaseModel, field_validator
from pydantic_core import PydanticCustomError

from .errors import (
    MSG_APPLICANT_NUMBER_CHARS,
    MSG_APPLICANT_NUMBER_LENGTH,
    MSG_INVALID_NAME,
    MSG_INVALID_STATUS,
)
from .transitions import STATUSES

# Extra fields in request bodies are ignored (pydantic default).

# ASCII only: full width letters, digits and hyphens are rejected, not converted.
_APPLICANT_NUMBER_RE = re.compile(r"[A-Za-z0-9-]+")


class JobCreate(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        value = value.strip()
        if not 1 <= len(value) <= 100:
            raise PydanticCustomError("invalid_name", MSG_INVALID_NAME)
        return value


class JobOut(BaseModel):
    id: int
    name: str


class ApplicationCreate(BaseModel):
    applicant_number: str

    @field_validator("applicant_number")
    @classmethod
    def _check_applicant_number(cls, value: str) -> str:
        value = value.strip()
        if not 1 <= len(value) <= 20:
            raise PydanticCustomError("invalid_applicant_number", MSG_APPLICANT_NUMBER_LENGTH)
        if not _APPLICANT_NUMBER_RE.fullmatch(value):
            raise PydanticCustomError("invalid_applicant_number", MSG_APPLICANT_NUMBER_CHARS)
        return value.upper()


class StatusChange(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def _check_status(cls, value: Any) -> str:
        if value not in STATUSES:
            raise PydanticCustomError("invalid_status", MSG_INVALID_STATUS)
        return value


class ApplicationOut(BaseModel):
    id: int
    job_id: int
    applicant_number: str
    status: str
