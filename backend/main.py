import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api import (
    extract_router,
    health_router,
    sdk_router,
    summary_router,
    upload_router,
    validate_router,
    websocket_router,
    workflow_router,
)
from automation.browser_manager import shutdown_browser
from config.settings import settings
from core.exceptions import AppError
from ocr.ocr_engine import init_ocr, shutdown_ocr

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_ocr(use_gpu=settings.OCR_USE_GPU, lang=settings.OCR_LANG)
    yield
    await shutdown_browser()
    shutdown_ocr()


app = FastAPI(
    title="GhostWorker API",
    description="Invisible AI workforce SDK, document intelligence, and automation",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(health_router, prefix=API_PREFIX)
app.include_router(sdk_router, prefix=API_PREFIX)
app.include_router(upload_router, prefix=API_PREFIX)
app.include_router(extract_router, prefix=API_PREFIX)
app.include_router(validate_router, prefix=API_PREFIX)
app.include_router(workflow_router, prefix=API_PREFIX)
app.include_router(summary_router, prefix=API_PREFIX)
app.include_router(websocket_router, prefix=API_PREFIX)


def _error_payload(code: str, message: str, details: list | None = None) -> dict:
    payload: dict = {"error": {"code": code, "message": message}}
    if details is not None:
        payload["error"]["details"] = details
    return payload


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(exc.code, exc.message),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail and "message" in detail:
        code = str(detail["code"])
        message = str(detail["message"])
    else:
        code = "HTTP_ERROR"
        message = str(detail) if detail else "Request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(code, message),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_error_payload(
            "VALIDATION_ERROR",
            "Request validation failed.",
            details=exc.errors(),
        ),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content=_error_payload(
            "INTERNAL_ERROR",
            "An unexpected error occurred. Please try again later.",
        ),
    )


@app.options("/{path:path}")
async def options_handler(path: str):
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "service": "GhostWorker API",
        "docs": "/docs",
        "health": f"{API_PREFIX}/health",
        "sdk": f"{API_PREFIX}/sdk/init",
    }
