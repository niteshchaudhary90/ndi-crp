"""Data provenance and source coverage endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import DataSourceItem
from app.services.analytics_service import get_data_sources


router = APIRouter(prefix="/data", tags=["Data Sources"])


@router.get("/sources", response_model=list[DataSourceItem])
def read_data_sources(db: Session = Depends(get_db)) -> list[DataSourceItem]:
    """Return registered data sources, URLs, licenses, and last retrieval timestamps."""
    rows = get_data_sources(db)
    return [DataSourceItem.model_validate(row) for row in rows]
