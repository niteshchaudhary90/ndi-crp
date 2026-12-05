"""Live official BIPAD/DHM alerts and river/rain threshold relay endpoint."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import LiveAlertsResponse
from app.services.live_alerts_service import get_live_alerts


router = APIRouter(prefix="/alerts", tags=["Live Alerts"])


@router.get("/live", response_model=LiveAlertsResponse)
def read_live_alerts(
    district_id: int | None = Query(default=None, ge=1),
    severity: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> LiveAlertsResponse:
    """Relay verified NDRRMA BIPAD alerts and DHM Danger/Warning station thresholds."""
    return get_live_alerts(db=db, district_id=district_id, severity=severity)
