"""Day 2 database-backed dashboard endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Day2Alert, Day2Drone, Day2Mission, SessionLocal

router = APIRouter(prefix="/api", tags=["Day 2 dashboard"])


def get_db():
    with SessionLocal() as session:
        yield session


@router.get("/dashboard")
def dashboard(session: Session = Depends(get_db)) -> dict:
    def count(model, **filters):
        return session.scalar(select(func.count()).select_from(model).filter_by(**filters)) or 0

    return {
        "data_status": "DATABASE",
        "drones": {"total": count(Day2Drone), "active": count(Day2Drone, status="ACTIVE"), "idle": count(Day2Drone, status="IDLE"), "maintenance": count(Day2Drone, status="MAINTENANCE")},
        "missions": {"total": count(Day2Mission), "active": count(Day2Mission, status="ACTIVE"), "completed": count(Day2Mission, status="COMPLETED")},
        "alerts": {"pending": count(Day2Alert, status="PENDING")},
    }
