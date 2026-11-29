"""Day 2 alert read API."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Day2Alert
from ..schemas import Day2AlertRead
from .day2_dashboard import get_db

router = APIRouter(prefix="/api/alerts", tags=["Day 2 alerts"])


@router.get("", response_model=list[Day2AlertRead])
def list_alerts(session: Session = Depends(get_db)):
    return list(session.scalars(select(Day2Alert).order_by(Day2Alert.created_at.desc())).all())
