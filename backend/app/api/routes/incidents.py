"""Disaster incident query and detail endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import IncidentDetailResponse, PaginatedIncidentsResponse
from app.services.analytics_service import get_incident_detail, list_incidents


router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=PaginatedIncidentsResponse)
def read_incidents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=500),
    disaster_type: str | None = Query(default=None),
    district_id: int | None = Query(default=None, ge=1),
    municipality_id: int | None = Query(default=None, ge=1),
    severity_tier: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    has_coordinates: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PaginatedIncidentsResponse:
    """Retrieve paginated historical disaster incidents with filtering."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date cannot be later than end_date.",
        )
    return list_incidents(
        db=db,
        page=page,
        page_size=page_size,
        disaster_type=disaster_type,
        district_id=district_id,
        municipality_id=municipality_id,
        severity_tier=severity_tier,
        start_date=start_date,
        end_date=end_date,
        search=search,
        has_coordinates=has_coordinates,
    )


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def read_incident_by_id(
    incident_id: int,
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    """Retrieve a single incident record with full impact and station context."""
    detail = get_incident_detail(db, incident_id)
    if detail is None:
        raise HTTPException(
            status_code=404,
            detail=f"Incident with id={incident_id} was not found.",
        )
    return detail
