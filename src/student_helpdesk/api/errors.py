"""The ONE file that turns errors into HTTP responses, in ONE shape.

{"error": {"code": ..., "message": ..., "details": [...]}}"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from student_helpdesk.core.errors import (
    AppError,
    EmptyDocumentError,
    FileTooLargeError,
    NotFoundError,
    UnavailableError,
    UnsupportedFileError,
)
from student_helpdesk.core.logging import get_logger

logger = get_logger(__name__)

STATUS_FOR = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    UnavailableError: status.HTTP_503_SERVICE_UNAVAILABLE,
    FileTooLargeError: 413,
    UnsupportedFileError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    EmptyDocumentError: 422,
}


def error_response(
    status_code: int, code: str, message: str, details: list | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details or []}},
    )


async def app_error_handler(request: Request, error: AppError) -> JSONResponse:
    status_code = next((s for kind, s in STATUS_FOR.items() if isinstance(error, kind)), 400)
    return error_response(status_code, error.code, error.message)


async def validation_error_handler(request: Request, error: RequestValidationError) -> JSONResponse:
    # Name the field and the problem, never echo the value: it may be private
    details = [
        {"field": ".".join(str(p) for p in e["loc"][1:]), "problem": e["msg"]}
        for e in error.errors()
    ]
    return error_response(422, "validation_error", "Some fields are missing or invalid.", details)


async def http_error_handler(request: Request, error: StarletteHTTPException) -> JSONResponse:
    code = "file_too_large" if error.status_code == 413 else "http_error"
    return error_response(error.status_code, code, str(error.detail))


async def unexpected_error_handler(request: Request, error: Exception) -> JSONResponse:
    logger.exception(
        "unexpected_error", method=request.method, path=request.url.path
    )  # the details go to the log...
    return error_response(
        500, "internal_error", "Something went wrong on our side. Please try again."
    )  # ...never to the caller


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
