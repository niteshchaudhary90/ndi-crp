"""Experimental ML risk classification endpoint."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import PredictionRequest, PredictionResponse
from app.services.ml_service import run_experimental_prediction


router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.post("", response_model=PredictionResponse)
def create_prediction(
    payload: PredictionRequest,
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Generate experimental historical activity tier classification and explanation."""
    result = run_experimental_prediction(db, payload)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"District with id={payload.district_id} was not found.",
        )
    return result
