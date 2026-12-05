"""Statistics and trend aggregation endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import (
    DistrictStatItem,
    OverviewStatisticsResponse,
    TrendsResponse,
)
from app.services.analytics_service import (
    get_district_statistics,
    get_overview_statistics,
    get_trends,
)


router = APIRouter(prefix="/statistics", tags=["Statistics"])


@router.get("/overview", response_model=OverviewStatisticsResponse)
def read_overview(db: Session = Depends(get_db)) -> OverviewStatisticsResponse:
    """Return overall historical incident counts, impacts, and recent events."""
    return get_overview_statistics(db)


@router.get("/districts", response_model=list[DistrictStatItem])
def read_district_statistics(
    disaster_type: str | None = Query(default=None),
    year: int | None = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
) -> list[DistrictStatItem]:
    """Return district-by-district historical disaster counts and impacts."""
    return get_district_statistics(db, disaster_type=disaster_type, year=year)


@router.get("/trends", response_model=TrendsResponse)
def read_trends(
    granularity: Literal["yearly", "monthly"] = Query(default="yearly"),
    district_id: int | None = Query(default=None, ge=1),
    start_year: int | None = Query(default=None, ge=2000, le=2100),
    end_year: int | None = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
) -> TrendsResponse:
    """Return yearly or monthly disaster trend series."""
    if start_year and end_year and start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year cannot be greater than end_year.",
        )
    return get_trends(
        db,
        granularity=granularity,
        district_id=district_id,
        start_year=start_year,
        end_year=end_year,
    )
