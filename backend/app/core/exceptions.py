"""Domain exceptions. Services raise these; the API layer maps them to HTTP responses."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.logging import logger


class AppError(Exception):
    status_code: int = status.HTTP_400_BAD_REQUEST
    default_detail: str = "Request could not be processed"

    def __init__(self, detail: str | None = None, *, status_code: int | None = None):
        self.detail = detail or self.default_detail
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Resource not found"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Resource already exists"


class AuthenticationError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Authentication failed"


class PermissionDeniedError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "You do not have permission to perform this action"


class ServiceUnavailableError(AppError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Service temporarily unavailable"


class UpstreamError(AppError):
    """An external dependency (GitHub, LLM provider) failed."""

    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "Upstream service error"


class GitHubAPIError(UpstreamError):
    def __init__(self, detail: str, *, upstream_status: int | None = None):
        # A GitHub 401 means the user's *GitHub* token is bad, not our session; returning 401 would
        # make the frontend think its own JWT expired. Surface it as a 400 the UI can act on.
        mapped = {
            400: status.HTTP_400_BAD_REQUEST,
            401: status.HTTP_400_BAD_REQUEST,
            403: status.HTTP_403_FORBIDDEN,
            404: status.HTTP_404_NOT_FOUND,
            422: 422,
        }
        super().__init__(detail, status_code=mapped.get(upstream_status or 0, status.HTTP_502_BAD_GATEWAY))
        self.upstream_status = upstream_status


class LLMError(UpstreamError):
    default_detail = "The AI provider failed to produce a response"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", path=request.url.path, error_type=type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )
