"""Day 2 mission API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Drone, Mission
from ..schemas import Day2MissionCreate, Day2MissionRead
from .day2_dashboard import get_db

router = APIRouter(prefix="/api/missions", tags=["Day 2 missions"])


@router.get("", response_model=list[Day2MissionRead])
def list_missions(session: Session = Depends(get_db)):
    return list(session.scalars(select(Mission).order_by(Mission.created_at.desc())).all())


@router.post("", response_model=Day2MissionRead, status_code=status.HTTP_201_CREATED)
def create_mission(payload: Day2MissionCreate, session: Session = Depends(get_db)):
    if payload.assigned_drone_id is not None and not session.get(Drone, payload.assigned_drone_id):
        raise HTTPException(400, "Assigned drone not found")
    mission = Mission(**payload.model_dump())
    session.add(mission)
    session.commit()
    session.refresh(mission)
    return mission
