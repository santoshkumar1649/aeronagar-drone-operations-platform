"""Database-backed mission management and controlled simulation API."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Drone, Mission
from ..schemas import (
    Day2MissionCreate,
    Day2MissionRead,
    Day3MissionStatus,
    MissionAssignmentCreate,
    MissionSimulationRead,
    MissionStatusUpdateDay3,
)
from .day2_dashboard import get_db

router = APIRouter(prefix="/api/missions", tags=["Day 2 missions"])

DEMO_ROUTE = [
    {"lat": 16.5131, "lng": 80.5165},
    {"lat": 16.5198, "lng": 80.5234},
    {"lat": 16.5272, "lng": 80.5311},
    {"lat": 16.5344, "lng": 80.5392},
]
AVAILABLE_DRONE_STATUSES = {"IDLE", "READY", "CHARGING"}


def _route_for(mission: Mission) -> list[dict[str, float]]:
    try:
        route = json.loads(mission.route_json or "[]")
    except json.JSONDecodeError:
        route = []
    return route if len(route) >= 2 else DEMO_ROUTE.copy()


def _telemetry_for(mission: Mission) -> dict[str, Any]:
    route = _route_for(mission)
    return {
        "simulated": True,
        "label": "SIMULATED TELEMETRY — NOT LIVE DRONE DATA",
        "battery_level": mission.battery_level,
        "altitude_m": mission.altitude_m,
        "latitude": mission.current_latitude if mission.current_latitude is not None else route[0]["lat"],
        "longitude": mission.current_longitude if mission.current_longitude is not None else route[0]["lng"],
        "flight_status": mission.flight_status,
        "progress_pct": mission.progress_pct,
    }


def _serialize(mission: Mission) -> dict[str, Any]:
    return {
        "id": mission.id,
        "mission_code": mission.mission_code,
        "title": mission.title,
        "mission_type": mission.mission_type,
        "status": "IN_PROGRESS" if mission.status == "ACTIVE" else mission.status,
        "priority": mission.priority,
        "assigned_drone_id": mission.assigned_drone_id,
        "operator_name": mission.operator_name,
        "start_location": mission.start_location,
        "destination": mission.destination,
        "created_at": mission.created_at,
        "route": _route_for(mission),
        "progress_pct": mission.progress_pct,
        "telemetry": _telemetry_for(mission),
    }


def _get_mission(mission_id: int, session: Session) -> Mission:
    mission = session.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    return mission


@router.get("", response_model=list[Day2MissionRead])
def list_missions(session: Session = Depends(get_db)):
    return [_serialize(mission) for mission in session.scalars(select(Mission).order_by(Mission.created_at.desc())).all()]


def _assign_drone(mission: Mission, drone_id: int, session: Session) -> None:
    drone = session.get(Drone, drone_id)
    if not drone:
        raise HTTPException(status_code=404, detail="Drone not found")
    if drone.status not in AVAILABLE_DRONE_STATUSES:
        raise HTTPException(status_code=409, detail="Drone is unavailable for assignment")
    assigned_elsewhere = session.scalar(
        select(Mission).where(
            Mission.assigned_drone_id == drone_id,
            Mission.id != mission.id,
            Mission.status.not_in(["COMPLETED"]),
        )
    )
    if assigned_elsewhere:
        raise HTTPException(status_code=409, detail="Drone is already assigned to another active mission")
    mission.assigned_drone_id = drone_id
    drone.status = "ACTIVE"
    if mission.status == "PENDING":
        mission.status = "ASSIGNED"


def _release_drone_if_unused(drone_id: int | None, session: Session) -> None:
    """Return a drone to IDLE once no non-terminal mission uses it."""
    if not drone_id:
        return
    drone = session.get(Drone, drone_id)
    if not drone or drone.status == "MAINTENANCE":
        return
    session.flush()
    active_mission = session.scalar(
        select(Mission).where(
            Mission.assigned_drone_id == drone_id,
            Mission.status.not_in(["COMPLETED", "ABORTED"]),
        )
    )
    if not active_mission:
        drone.status = "IDLE"


@router.post("", response_model=Day2MissionRead, status_code=status.HTTP_201_CREATED)
def create_mission(payload: Day2MissionCreate, session: Session = Depends(get_db)):
    route = payload.route or DEMO_ROUTE
    mission_data = payload.model_dump(exclude={"route"})
    mission_data["route_json"] = json.dumps([
        point.model_dump() if hasattr(point, "model_dump") else point for point in route
    ])
    mission = Mission(**mission_data)
    if payload.assigned_drone_id is not None:
        _assign_drone(mission, payload.assigned_drone_id, session)
    session.add(mission)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Mission code already exists") from exc
    session.refresh(mission)
    return _serialize(mission)


@router.get("/{mission_id}", response_model=Day2MissionRead)
def get_mission(mission_id: int, session: Session = Depends(get_db)):
    return _serialize(_get_mission(mission_id, session))


@router.post("/{mission_id}/assign", response_model=Day2MissionRead)
def assign_mission(mission_id: int, payload: MissionAssignmentCreate, session: Session = Depends(get_db)):
    mission = _get_mission(mission_id, session)
    if mission.status == "COMPLETED":
        raise HTTPException(status_code=409, detail="Completed missions cannot be reassigned")
    _assign_drone(mission, payload.drone_id, session)
    session.commit()
    session.refresh(mission)
    return _serialize(mission)


@router.patch("/{mission_id}/status", response_model=Day2MissionRead)
def update_mission_status(mission_id: int, payload: MissionStatusUpdateDay3, session: Session = Depends(get_db)):
    target = payload.status
    mission = _get_mission(mission_id, session)
    if target == mission.status or (mission.status == "ACTIVE" and target == "IN_PROGRESS"):
        return _serialize(mission)
    if target in {"ASSIGNED", "IN_PROGRESS"} and mission.assigned_drone_id is None:
        raise HTTPException(status_code=409, detail="Assign a drone before advancing the mission")
    allowed = {
        "PENDING": {"ASSIGNED"},
        "ASSIGNED": {"IN_PROGRESS"},
        "IN_PROGRESS": {"COMPLETED"},
        "ACTIVE": {"COMPLETED"},
        "COMPLETED": set(),
    }
    if target not in allowed.get(mission.status, set()):
        raise HTTPException(status_code=409, detail=f"Invalid mission transition: {mission.status} -> {target}")
    mission.status = target
    if target == "COMPLETED":
        mission.progress_pct = 100
        mission.flight_status = "LANDED"
        _release_drone_if_unused(mission.assigned_drone_id, session)
    elif target == "ABORTED":
        mission.flight_status = "GROUND"
        _release_drone_if_unused(mission.assigned_drone_id, session)
    session.commit()
    session.refresh(mission)
    return _serialize(mission)


@router.post("/{mission_id}/simulate", response_model=MissionSimulationRead)
def simulate_mission(mission_id: int, session: Session = Depends(get_db)):
    mission = _get_mission(mission_id, session)
    if mission.status == "PENDING":
        if mission.assigned_drone_id is None:
            raise HTTPException(status_code=409, detail="Assign a drone before starting simulation")
        mission.status = "ASSIGNED"
    if mission.status == "ASSIGNED":
        mission.status = "IN_PROGRESS"
        mission.flight_status = "IN_FLIGHT"
        mission.progress_pct = 0
        mission.simulation_step = 0
    elif mission.status in {"IN_PROGRESS", "ACTIVE"}:
        route = _route_for(mission)
        next_step = min(mission.simulation_step + 1, len(route) - 1)
        mission.simulation_step = next_step
        mission.progress_pct = round((next_step / (len(route) - 1)) * 100)
        point = route[next_step]
        mission.current_latitude = point["lat"]
        mission.current_longitude = point["lng"]
        mission.altitude_m = 75.0
        mission.battery_level = max(20, 100 - mission.progress_pct // 2)
        mission.status = "IN_PROGRESS"
        mission.flight_status = "IN_FLIGHT"
        if next_step == len(route) - 1:
            mission.status = "COMPLETED"
            mission.flight_status = "LANDED"
            mission.progress_pct = 100
            _release_drone_if_unused(mission.assigned_drone_id, session)
    elif mission.status != "COMPLETED":
        raise HTTPException(status_code=409, detail="Mission cannot be simulated from its current state")
    session.commit()
    session.refresh(mission)
    return {"mission": _serialize(mission), "simulation": {"simulated": True, "step": mission.simulation_step}}


@router.delete("/{mission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mission(mission_id: int, session: Session = Depends(get_db)) -> None:
    """Delete a terminal mission without orphaning delivery records."""
    mission = _get_mission(mission_id, session)
    if mission.status in {"IN_PROGRESS", "ACTIVE"}:
        raise HTTPException(status_code=409, detail="In-progress missions must be completed or aborted before deletion.")
    linked_delivery = session.connection().exec_driver_sql(
        "SELECT 1 FROM medicine_deliveries WHERE mission_id = ? LIMIT 1", (mission.id,)
    ).first()
    if linked_delivery:
        raise HTTPException(status_code=409, detail="This mission is linked to a delivery record and cannot be deleted.")
    drone_id = mission.assigned_drone_id
    session.delete(mission)
    _release_drone_if_unused(drone_id, session)
    session.commit()
