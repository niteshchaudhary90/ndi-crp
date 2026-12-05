"""Locations endpoint exposing standardized Nepal districts, municipalities, and stations."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import LocationsResponse
from app.services.analytics_service import get_locations


router = APIRouter(prefix="/locations", tags=["Locations"])


@router.get("", response_model=LocationsResponse)
def read_locations(
    district_id: int | None = Query(default=None, ge=1),
    include_stations: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> LocationsResponse:
    """Return districts, municipalities, and hydro-met station metadata."""
    return get_locations(db, district_id=district_id, include_stations=include_stations)
