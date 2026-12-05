"""Health check endpoint verifying database and ML model readiness."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.api_schemas import HealthResponse
from app.services.ml_service import is_model_ready


router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify PostgreSQL connectivity and ML artifact availability."""
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection check failed.",
        ) from exc

    return HealthResponse(
        status="ok",
        database=db_status,
        model_loaded=is_model_ready(),
        model_version=settings.active_model_version,
        timestamp_utc=datetime.now(timezone.utc),
    )
