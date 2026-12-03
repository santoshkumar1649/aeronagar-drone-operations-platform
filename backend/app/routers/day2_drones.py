"""Day 2 SQLAlchemy drone CRUD API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Drone, Mission
from ..schemas import Day2DroneCreate, Day2DroneRead
from .day2_dashboard import get_db

router = APIRouter(prefix="/api/drones", tags=["Day 2 drones"])


@router.get("", response_model=list[Day2DroneRead])
def list_drones(session: Session = Depends(get_db)):
    return list(session.scalars(select(Drone).order_by(Drone.id)).all())


@router.get("/{drone_id}", response_model=Day2DroneRead)
def get_drone(drone_id: int, session: Session = Depends(get_db)):
    drone = session.get(Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    return drone


@router.get("/{drone_id}/details")
def get_drone_details(drone_id: int, session: Session = Depends(get_db)):
    drone = session.get(Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    missions = session.scalars(
        select(Mission).where(Mission.assigned_drone_id == drone_id).order_by(Mission.created_at.desc())
    ).all()
    def mission_summary(mission):
        return {
            "id": mission.id,
            "mission_code": mission.mission_code,
            "title": mission.title,
            "status": mission.status,
            "operator_name": mission.operator_name,
            "destination": mission.destination,
            "route": __import__("json").loads(mission.route_json or "[]"),
        }
    return {
        "drone": {
            "id": drone.id,
            "drone_code": drone.drone_code,
            "name": drone.name,
            "model": drone.model,
            "status": drone.status,
            "battery_level": drone.battery_level,
            "latitude": drone.latitude,
            "longitude": drone.longitude,
            "last_seen": drone.last_seen,
        },
        "assigned_mission": next((mission_summary(item) for item in missions if item.status not in {"COMPLETED", "ABORTED"}), None),
        "mission_history": [mission_summary(item) for item in missions],
    }


@router.post("", response_model=Day2DroneRead, status_code=status.HTTP_201_CREATED)
def create_drone(payload: Day2DroneCreate, session: Session = Depends(get_db)):
    drone = Drone(**payload.model_dump())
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
    drone = session.get(Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    for key, value in payload.model_dump().items():
        setattr(drone, key, value)
    session.commit()
    session.refresh(drone)
    return drone


@router.delete("/{drone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_drone(drone_id: int, session: Session = Depends(get_db)):
    drone = session.get(Drone, drone_id)
    if not drone:
        raise HTTPException(404, "Drone not found")
    session.delete(drone)
    session.commit()
