"""Day 2 database-backed dashboard endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Alert, Drone, Mission, SessionLocal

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
        "drones": {"total": count(Drone), "active": count(Drone, status="ACTIVE"), "idle": count(Drone, status="IDLE"), "maintenance": count(Drone, status="MAINTENANCE")},
        "missions": {"total": count(Mission), "active": count(Mission, status="ACTIVE"), "completed": count(Mission, status="COMPLETED")},
        "alerts": {"pending": count(Alert, status="PENDING")},
    }
