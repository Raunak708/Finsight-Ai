from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from schemas import AnalyticsSummaryResponse
from services.analytics_service import get_analytics_summary

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary(db: Session = Depends(get_db)):
    """Return aggregated income, expenses, savings metrics, category breakdown, and monthly trends."""
    return get_analytics_summary(db)
