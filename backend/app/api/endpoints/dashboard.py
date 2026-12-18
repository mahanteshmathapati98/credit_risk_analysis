from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database.session import get_db
from ...services.dashboard_service import DashboardService
from ...schemas.dashboard import DashboardStatsResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("", response_model=DashboardStatsResponse)
def get_dashboard(db: Session = Depends(get_db)):
    return DashboardService.get_dashboard_data(db)
