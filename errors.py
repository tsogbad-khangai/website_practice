from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

# Messages shown to the user. Codes are stable identifiers for clients.
MSG_INVALID_INPUT = "入力内容が正しくありません。"
MSG_INVALID_NAME = "求人名は前後の空白を除いて1〜100文字で入力してください。"
MSG_APPLICANT_NUMBER_LENGTH = "応募者番号は前後の空白を除いて1〜20文字で入力してください。"
MSG_APPLICANT_NUMBER_CHARS = "応募者番号は半角英字・半角数字・半角ハイフン(-)のみで入力してください。"
MSG_INVALID_STATUS = "ステータスの値が正しくありません。"
MSG_JOB_NOT_FOUND = "求人が見つかりません。"
MSG_APPLICATION_NOT_FOUND = "応募が見つかりません。"
MSG_DUPLICATE_APPLICANT_NUMBER = "この応募者番号はこの求人にすでに登録されています。"
MSG_INVALID_TRANSITION = "このステータス変更はできません。"
MSG_NOT_FOUND = "ページが見つかりません。"
MSG_METHOD_NOT_ALLOWED = "この操作はできません。"
MSG_DATABASE_UNAVAILABLE = "データベースに接続できません。"
MSG_INTERNAL = "サーバーでエラーが発生しました。"

# Validation errors raised by our own validators carry their code as the error type.
CUSTOM_VALIDATION_CODES = {"invalid_name", "invalid_applicant_number", "invalid_status"}

# Fallback per body field when pydantic itself rejects the value (missing, wrong type, ...).
FIELD_ERRORS = {
    "name": ("invalid_name", MSG_INVALID_NAME),
    "applicant_number": ("invalid_applicant_number", MSG_APPLICANT_NUMBER_CHARS),
    "status": ("invalid_status", MSG_INVALID_STATUS),
}


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": code, "message": message})


def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    first = errors[0] if errors else {}
    loc = first.get("loc", ())
    # Only body fields get field specific messages; path parameters stay generic.
    field = loc[-1] if len(loc) == 2 and loc[0] == "body" else None
    if first.get("type") in CUSTOM_VALIDATION_CODES:
        return error_response(422, first["type"], first["msg"])
    if field in FIELD_ERRORS:
        code, message = FIELD_ERRORS[field]
        return error_response(422, code, message)
    return error_response(422, "invalid_input", MSG_INVALID_INPUT)


def _api_error(_: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message)


def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code == 404:
        return error_response(404, "not_found", MSG_NOT_FOUND)
    if exc.status_code == 405:
        return error_response(405, "method_not_allowed", MSG_METHOD_NOT_ALLOWED)
    return error_response(exc.status_code, "http_error", MSG_INVALID_INPUT)


def _unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    return error_response(500, "internal_error", MSG_INTERNAL)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected_error)
