"""Day 2 SQLAlchemy drone CRUD API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Day2Drone, SessionLocal
from ..schemas import Day2DroneCreate, Day2DroneRead
from .day2_dashboard import get_db

router = APIRouter(prefix="/api/drones", tags=["Day 2 drones"])


@router.get("", response_model=list[Day2DroneRead])
def list_drones(session: Session = Depends(get_db)):
    return list(session.scalars(select(Day2Drone).order_by(Day2Drone.id)).all())


@router.get("/{drone_id}", response_model=Day2DroneRead)
def get_drone(drone_id: int, session: Session = Depends(get_db)):
    drone = session.get(Day2Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    return drone


@router.post("", response_model=Day2DroneRead, status_code=status.HTTP_201_CREATED)
def create_drone(payload: Day2DroneCreate, session: Session = Depends(get_db)):
    drone = Day2Drone(**payload.model_dump())
    session.add(drone)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "Drone code already exists") from exc
    session.refresh(drone)
    return drone


@router.put("/{drone_id}", response_model=Day2DroneRead)
def update_drone(drone_id: int, payload: Day2DroneCreate, session: Session = Depends(get_db)):
    drone = session.get(Day2Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    for key, value in payload.model_dump().items():
        setattr(drone, key, value)
    session.commit()
    session.refresh(drone)
    return drone


@router.delete("/{drone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_drone(drone_id: int, session: Session = Depends(get_db)):
    drone = session.get(Day2Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    session.delete(drone)
    session.commit()
