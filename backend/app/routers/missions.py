"""Drone mission planning and lifecycle management endpoints."""

import json
import math
from fastapi import APIRouter, HTTPException, Query

from ..database import db_session
from ..schemas import MissionCreate, MissionStatusUpdate
from ..services.gis_engine import validate_corridor


router = APIRouter(prefix="/missions", tags=["Missions"])


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _route_metrics(waypoints: list[dict], speed_mps: float) -> tuple[float, float]:
    """Calculate total corridor distance (km) and estimated flight time (min)."""
    total_km = 0.0
    for idx in range(len(waypoints) - 1):
        total_km += _haversine_km(
            waypoints[idx]["lat"],
            waypoints[idx]["lng"],
            waypoints[idx + 1]["lat"],
            waypoints[idx + 1]["lng"],
        )
    duration_min = (total_km * 1000.0) / max(speed_mps, 1.0) / 60.0
    return round(total_km, 2), round(max(duration_min, 1.0), 1)


def _serialize_mission(row) -> dict:
    item = dict(row)
    item["waypoints"] = json.loads(item.pop("waypoints_json", "[]"))
    return item


@router.get("")
def list_missions(
    status: str | None = Query(default=None),
    zone_id: str | None = Query(default=None),
) -> list[dict]:
    """Return scheduled, active, and completed drone missions."""
    query = "SELECT * FROM missions WHERE 1=1"
    params: list[str] = []
    if status:
        query += " AND status = ?"
        params.append(status.upper())
    if zone_id:
        query += " AND zone_id = ?"
        params.append(zone_id)
    query += " ORDER BY id DESC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_serialize_mission(r) for r in rows]


@router.post("", status_code=201)
def create_mission(payload: MissionCreate) -> dict:
    """Plan a new autonomous drone mission after drone & GIS airspace validation."""
    waypoints = [wp.model_dump() for wp in payload.waypoints]
    distance_km, est_min = _route_metrics(waypoints, payload.speed_mps)

    with db_session() as conn:
        drone = conn.execute(
            "SELECT * FROM drones WHERE drone_code = ?",
            (payload.drone_code.upper(),),
        ).fetchone()
        if not drone:
            raise HTTPException(status_code=404, detail="Assigned drone not found.")
        if drone["status"] == "MAINTENANCE":
            raise HTTPException(
                status_code=400,
                detail=f"Drone {payload.drone_code} is under maintenance and cannot be dispatched.",
            )

        corridor_check = validate_corridor(
            waypoints=waypoints,
            altitude_m=payload.altitude_m,
            battery_pct=int(drone["battery_pct"]),
        )
        if corridor_check["clearance"] == "BLOCKED_NO_FLY":
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Flight corridor intersects Amaravati NO-FLY geofence.",
                    "violations": corridor_check["violations"],
                },
            )

        count_row = conn.execute("SELECT COUNT(*) AS cnt FROM missions").fetchone()
        next_num = 101 + int(count_row["cnt"])
        mission_code = f"MSN-2026-{next_num}"

        conn.execute(
            """
            INSERT INTO missions (
                mission_code, title, mission_type, zone_id, drone_code,
                status, altitude_m, speed_mps, scheduled_at, progress_pct,
                waypoints_json, distance_km, estimated_duration_min, geofence_clearance
            ) VALUES (?, ?, ?, ?, ?, 'PLANNED', ?, ?, ?, 0, ?, ?, ?, ?)
            """,
            (
                mission_code,
                payload.title,
                payload.mission_type.upper(),
                payload.zone_id,
                payload.drone_code.upper(),
                payload.altitude_m,
                payload.speed_mps,
                payload.scheduled_at,
                json.dumps(waypoints),
                distance_km,
                est_min,
                corridor_check["clearance"],
            ),
        )
        row = conn.execute(
            "SELECT * FROM missions WHERE mission_code = ?",
            (mission_code,),
        ).fetchone()
    return _serialize_mission(row)


@router.patch("/{mission_code}/status")
def update_mission_status(mission_code: str, payload: MissionStatusUpdate) -> dict:
    """Transition a mission between PLANNED, IN_PROGRESS, COMPLETED, and ABORTED."""
    with db_session() as conn:
        existing = conn.execute(
            "SELECT * FROM missions WHERE mission_code = ?",
            (mission_code.upper(),),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Mission not found.")

        progress = payload.progress_pct
        if progress is None:
            if payload.status == "COMPLETED":
                progress = 100
            elif payload.status == "IN_PROGRESS" and existing["progress_pct"] == 0:
                progress = 15
            else:
                progress = existing["progress_pct"]

        conn.execute(
            "UPDATE missions SET status = ?, progress_pct = ? WHERE mission_code = ?",
            (payload.status, progress, mission_code.upper()),
        )

        # Keep assigned drone status synchronized with active mission state
        if payload.status == "IN_PROGRESS":
            conn.execute(
                "UPDATE drones SET status = 'ACTIVE', altitude_m = ? WHERE drone_code = ?",
                (existing["altitude_m"], existing["drone_code"]),
            )
        elif payload.status in ("COMPLETED", "ABORTED"):
            conn.execute(
                "UPDATE drones SET status = 'READY', altitude_m = 0.0 WHERE drone_code = ?",
                (existing["drone_code"],),
            )

        row = conn.execute(
            "SELECT * FROM missions WHERE mission_code = ?",
            (mission_code.upper(),),
        ).fetchone()
    return _serialize_mission(row)
