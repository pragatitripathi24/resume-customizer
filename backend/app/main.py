"""FastAPI application entrypoint."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import api_router
from app.config import get_settings
from app.core.exceptions import AppError
from app.core.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="ResumeAI API",
        version="1.0.0",
        summary="Parse, customize, and download resumes.",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    application.include_router(api_router)
    application.add_exception_handler(AppError, _app_error_handler)
    application.add_exception_handler(RequestValidationError, _validation_handler)
    application.add_exception_handler(Exception, _unexpected_handler)
    return application


async def _app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message, "code": exc.code})


async def _validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    message = "Please check the form and try again."
    errors = exc.errors()
    if errors:
        raw = errors[0].get("msg", "")
        cleaned = str(raw).removeprefix("Value error, ").strip()
        if cleaned and cleaned.lower() != "field required":
            message = cleaned
        elif errors[0].get("type") == "missing":
            message = "A required field is missing."
    return JSONResponse(status_code=422, content={"detail": message, "code": "validation_error"})


async def _unexpected_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc.__class__.__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong. Please try again.", "code": "internal_error"},
    )


app = create_app()
