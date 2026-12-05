"""Model metadata, evaluation benchmarks, and feature importance endpoint."""

from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.services.ml_service import get_model_metadata


router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/info")
def read_model_info() -> dict[str, Any]:
    """Return trained model metrics, feature importance, and methodological limitations."""
    try:
        return get_model_metadata()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Trained model metadata artifact is currently unavailable.",
        ) from exc
