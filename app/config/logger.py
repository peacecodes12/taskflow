import sys
import time
import uuid
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.config.config import get_settings

settings = get_settings()


def setup_logger() -> None:
    """Configure loguru for structured JSON output in prod, pretty in dev."""
    logger.remove()

    if settings.APP_ENV == "production":
        logger.add(
            sys.stdout,
            format=(
                '{{"time":"{time:YYYY-MM-DDTHH:mm:ss.SSSZ}",'
                '"level":"{level}",'
                '"message":"{message}",'
                '"module":"{module}",'
                '"function":"{function}",'
                '"line":{line},'
                '"extra":{extra}}}'
            ),
            level="INFO",
            serialize=False,
            backtrace=False,
            diagnose=False,
        )
    else:
        logger.add(
            sys.stdout,
            colorize=True,
            format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | <cyan>{module}</cyan>:<cyan>{line}</cyan> - <level>{message}</level> | {extra}",
            level="DEBUG",
        )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request: method, path, status code, duration, request-id."""

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        start = time.perf_counter()

        with logger.contextualize(request_id=request_id):
            logger.info(
                "Request started",
                method=request.method,
                path=request.url.path,
                query=str(request.query_params) or None,
            )

            response = await call_next(request)

            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                "Request finished",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
            )

        response.headers["X-Request-ID"] = request_id
        return response