"""FastAPI application entrypoint for NDI-CRP."""

import logging
import time

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    alerts,
    assistant,
    data_sources,
    health,
    incidents,
    locations,
    models,
    predictions,
    statistics,
)
from app.core.config import get_settings
from app.core.logging_config import configure_logging


settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("ndi_crp.api")

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Educational and analytical REST API exploring Nepal historical floods, landslides, "
        "heavy rainfall incidents, DHM station feeds, and experimental ML activity classifications."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log request method, path, status code, and processing duration."""
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    logger.info("%s %s -> %d (%.2f ms)", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return sanitized error payload without leaking stack traces or DB internals."""
    logger.exception("Unhandled error during %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


API_PREFIX = "/api"
app.include_router(health.router, prefix=API_PREFIX)
app.include_router(incidents.router, prefix=API_PREFIX)
app.include_router(statistics.router, prefix=API_PREFIX)
app.include_router(locations.router, prefix=API_PREFIX)
app.include_router(predictions.router, prefix=API_PREFIX)
app.include_router(models.router, prefix=API_PREFIX)
app.include_router(data_sources.router, prefix=API_PREFIX)
app.include_router(alerts.router, prefix=API_PREFIX)
app.include_router(assistant.router, prefix=API_PREFIX)
