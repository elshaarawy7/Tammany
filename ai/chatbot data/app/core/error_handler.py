from collections.abc import Mapping
from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

CONFLICT = 409
UNAUTHORIZED = 401
VALIDATION_ERROR = 422


class ApiError(Exception):
    """Error that the API renders in the standardized error format."""

    def __init__(self, status_code: int, error_type: str, message: str, fallback: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_type = error_type
        self.message = message
        self.fallback = fallback


def email_exists_error() -> ApiError:
    return ApiError(
        CONFLICT,
        "EMAIL_EXISTS",
        "An account with this email already exists.",
        "Try logging in or use a different email address.",
    )


def invalid_credentials_error() -> ApiError:
    return ApiError(
        UNAUTHORIZED,
        "INVALID_CREDENTIALS",
        "Incorrect email or password.",
        "Check your email and password, then try again.",
    )


def session_expired_error() -> ApiError:
    return ApiError(
        UNAUTHORIZED,
        "SESSION_EXPIRED",
        "Your session is missing, invalid, or expired.",
        "Log in again to get a new access token.",
    )


def error_response(
    status_code: int,
    error_type: str,
    message: str,
    fallback: str,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    # RFC 9110 requires a WWW-Authenticate header on every 401 response.
    if status_code == UNAUTHORIZED and headers is None:
        headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(
        status_code=status_code,
        content={
            "httpStatusCode": status_code,
            "errorType": error_type,
            "errorMessage": message,
            "fallbackInstruction": fallback,
        },
        headers=headers,
    )


def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status_code, exc.error_type, exc.message, exc.fallback)


def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    problems = []
    for error in exc.errors():
        # loc looks like ("body", "password"): the first entry is only the input source,
        # and integer entries are list indexes.
        field = ".".join(str(part) for part in error["loc"][1:] if isinstance(part, str))
        message = error["msg"].removeprefix("Value error, ")
        problems.append(f"{field or 'request body'}: {message}")
    return error_response(
        VALIDATION_ERROR,
        "VALIDATION_ERROR",
        "; ".join(problems),
        "Fix the listed fields and send the request again.",
    )


def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Catches HTTPException raised anywhere else, e.g. 404 for unknown routes.
    try:
        code = HTTPStatus(exc.status_code)
        error_type, default_message = code.name, code.phrase
    except ValueError:
        error_type, default_message = f"HTTP_{exc.status_code}", "Request failed."
    message = exc.detail if isinstance(exc.detail, str) and exc.detail else default_message
    return error_response(exc.status_code, error_type, message, "Check the request and try again.", exc.headers)
