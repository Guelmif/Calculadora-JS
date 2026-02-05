from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.cron import CronRunResponse
from app.services.notifier import NotifierService

router = APIRouter(prefix="/cron", tags=["cron"])


@router.post("/check-events", response_model=CronRunResponse)
def check_events(
    lead_minutes: int | None = Query(default=None, ge=1, le=1440),
    tolerance_minutes: int | None = Query(default=None, ge=0, le=60),
    x_cron_secret: str = Header(alias="X-CRON-SECRET"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if x_cron_secret != settings.cron_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid cron secret")

    service = NotifierService(db=db, settings=settings)
    return service.run(lead_minutes=lead_minutes, tolerance_minutes=tolerance_minutes)
