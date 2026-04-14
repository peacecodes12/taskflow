from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config.config import get_settings
from app.config.database import close_pools, init_pools
from app.config.exceptions import AppException
from app.config.logger import RequestLoggingMiddleware, setup_logger
from app.config.responses import error_response
from app.modules.auth.router import router as auth_router
from app.modules.project.router import router as projects_router
from app.modules.tasks.router import router as tasks_router


settings = get_settings()


# ── Lifespan: startup + graceful shutdown ─────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logger()
    await init_pools()
    yield
    # Everything below runs on SIGTERM / shutdown
    await close_pools()


# ── App init ──────────────────────────────────────────────────────────────────

app = FastAPI(
    title="TaskFlow API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(RequestLoggingMiddleware)


# ── Global exception handlers ─────────────────────────────────────────────────

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """Handles all domain exceptions (401, 403, 404, 409, 422) uniformly."""
    from loguru import logger
    logger.warning(
        "Domain exception",
        path=request.url.path,
        status_code=exc.status_code,
        error=exc.error,
    )
    return error_response(
        error=exc.error,
        status_code=exc.status_code,
        detail=exc.detail,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    fields = {}

    for e in exc.errors():
        loc = e.get("loc", [])
        path = [str(l) for l in loc if l != "body"]

        msg = e.get("msg", "Invalid value")

        # 🔥 Only tweak "missing" → "is required"
        if e.get("type") == "missing":
            msg = "is required"

        if path:
            field = ".".join(path)
            fields[field] = msg
        else:
            fields["body"] = msg

    return JSONResponse(
        status_code=422,
        content={
            "error": "validation failed",
            "fields": fields,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all for unexpected errors — logs full traceback, returns 500."""
    from loguru import logger
    logger.exception("Unhandled exception", path=request.url.path)
    return error_response(
        error="An unexpected error occurred",
        status_code=500,
        detail=None,
    )


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router,     prefix="/auth")
app.include_router(projects_router, prefix="/projects")
app.include_router(tasks_router,    prefix="")


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
