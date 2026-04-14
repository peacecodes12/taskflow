from typing import Any


class AppException(Exception):
    """Base exception for all domain errors."""

    def __init__(
        self,
        error: str,
        status_code: int = 500,
        detail: Any = None,
    ) -> None:
        self.error = error
        self.status_code = status_code
        self.detail = detail
        super().__init__(error)


class UnauthorizedException(AppException):
    """401 — missing or invalid credentials."""

    def __init__(self, error: str = "unauthorized", detail: Any = None):
        super().__init__(error=error, status_code=401, detail=detail)


class ForbiddenException(AppException):
    """403 — authenticated but not allowed to perform this action."""

    def __init__(self, error: str = "forbidden", detail: Any = None):
        super().__init__(error=error, status_code=403, detail=detail)


class NotFoundException(AppException):
    """404 — resource does not exist."""

    def __init__(self, resource: str = "Resource", detail: Any = None):
        super().__init__(error="not found", status_code=404, detail=detail)


class ConflictException(AppException):
    """409 — uniqueness or state conflict."""

    def __init__(self, error: str = "Conflict", detail: Any = None):
        super().__init__(error=error, status_code=409, detail=detail)


class UnprocessableException(AppException):
    """422 — semantic validation failure (beyond Pydantic schema)."""

    def __init__(self, error: str = "unprocessable request", detail: Any = None):
        super().__init__(error=error, status_code=422, detail=detail)