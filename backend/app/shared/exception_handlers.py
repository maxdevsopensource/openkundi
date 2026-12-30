import logging
import uuid

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import OpenKundiException

logger = logging.getLogger("openkundi.application")


def request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    if isinstance(value, str) and value:
        return value
    return str(uuid.uuid4())


def error_envelope(
    request: Request,
    code: str,
    message: str,
    details: list[dict[str, str | None]] | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "code": code,
        "message": message,
        "request_id": request_id(request),
    }
    if details is not None:
        payload["details"] = details
    return {"error": payload}


async def openkundi_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, OpenKundiException):
        raise exc
    response = JSONResponse(
        status_code=exc.status_code,
        content=error_envelope(request, exc.code, exc.message, exc.details),
    )
    response.headers["X-Request-ID"] = request_id(request)
    return response


async def request_validation_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"]),
            "code": "INVALID_VALUE",
            "message": error["msg"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=error_envelope(
            request,
            "VALIDATION_ERROR",
            "One or more request fields are invalid.",
            details,
        ),
    )


async def starlette_http_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        raise exc
    code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
    message = "The requested resource was not found." if exc.status_code == 404 else str(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_envelope(request, code, message),
    )


async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unexpected application error",
        extra={"request_id": request_id(request)},
    )
    return JSONResponse(
        status_code=500,
        content=error_envelope(
            request,
            "INTERNAL_ERROR",
            "An unexpected error occurred.",
        ),
    )
