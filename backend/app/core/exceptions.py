from http import HTTPStatus


class OpenKundiException(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR,
        details: list[dict[str, str | None]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class AuthenticationRequiredException(OpenKundiException):
    def __init__(self) -> None:
        super().__init__(
            code="UNAUTHENTICATED",
            message="Authentication is required.",
            status_code=HTTPStatus.UNAUTHORIZED,
        )


class AuthorizationDeniedException(OpenKundiException):
    def __init__(self) -> None:
        super().__init__(
            code="FORBIDDEN",
            message="You do not have permission to perform this operation.",
            status_code=HTTPStatus.FORBIDDEN,
        )


class ResourceNotFoundException(OpenKundiException):
    def __init__(self) -> None:
        super().__init__(
            code="NOT_FOUND",
            message="The requested resource was not found.",
            status_code=HTTPStatus.NOT_FOUND,
        )


class ConflictException(OpenKundiException):
    def __init__(self, message: str = "The operation conflicts with the current resource state.") -> None:
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=HTTPStatus.CONFLICT,
        )


class RateLimitedException(OpenKundiException):
    def __init__(self) -> None:
        super().__init__(
            code="RATE_LIMITED",
            message="The request rate limit has been exceeded.",
            status_code=HTTPStatus.TOO_MANY_REQUESTS,
        )
