"""Day 2 database-backed dashboard endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import db_session
from ..models import Alert, Drone, Mission, SessionLocal

router = APIRouter(prefix="/api", tags=["Day 2 dashboard"])


def get_db():
    with SessionLocal() as session:
        yield session


@router.get("/dashboard")
def dashboard(session: Session = Depends(get_db)) -> dict:
    def count(model, **filters):
        return session.scalar(select(func.count()).select_from(model).filter_by(**filters)) or 0

    active_missions = sum(count(Mission, status=value) for value in ("ACTIVE", "ASSIGNED", "IN_PROGRESS"))
    with db_session() as conn:
        delivery_rows = conn.execute("SELECT status FROM medicine_deliveries").fetchall()
    delivery_statuses = [row["status"] for row in delivery_rows]
    return {
        "data_status": "DATABASE",
        "drones": {"total": count(Drone), "active": count(Drone, status="ACTIVE"), "idle": count(Drone, status="IDLE"), "maintenance": count(Drone, status="MAINTENANCE")},
        "missions": {"total": count(Mission), "active": active_missions, "completed": count(Mission, status="COMPLETED")},
        "alerts": {"pending": count(Alert, status="PENDING")},
        "deliveries": {
            "total": len(delivery_statuses),
            "active": sum(status in {"ASSIGNED", "READY_FOR_DEPARTURE", "IN_TRANSIT"} for status in delivery_statuses),
            "completed": delivery_statuses.count("DELIVERED"),
            "failed": sum(status in {"FAILED", "CANCELLED"} for status in delivery_statuses),
        },
    }
