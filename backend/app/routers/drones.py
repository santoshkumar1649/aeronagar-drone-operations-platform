"""Drone fleet registry and telemetry endpoints."""

import sqlite3
from fastapi import APIRouter, HTTPException, Query

from ..database import db_session
from ..schemas import DroneCreate, DroneUpdate


router = APIRouter(prefix="/drones", tags=["Drones"])


@router.get("")
def list_drones(
    status: str | None = Query(default=None),
    zone_id: str | None = Query(default=None),
) -> list[dict]:
    """List all registered drones with optional status or zone filter."""
    query = "SELECT * FROM drones WHERE 1=1"
    params: list[str] = []
    if status:
        query += " AND status = ?"
        params.append(status.upper())
    if zone_id:
        query += " AND assigned_zone = ?"
        params.append(zone_id)
    query += " ORDER BY drone_code ASC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
def register_drone(payload: DroneCreate) -> dict:
    """Register a new UAV into the AeroNagar fleet."""
    with db_session() as conn:
        try:
            conn.execute(
                """
                INSERT INTO drones (
                    drone_code, name, model, payload, status, battery_pct,
                    flight_hours, max_wind_mps, assigned_zone, latitude,
                    longitude, altitude_m, last_maintenance
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.drone_code.upper(),
                    payload.name,
                    payload.model,
                    payload.payload,
                    payload.status,
                    payload.battery_pct,
                    payload.flight_hours,
                    payload.max_wind_mps,
                    payload.assigned_zone,
                    payload.latitude,
                    payload.longitude,
                    payload.altitude_m,
                    payload.last_maintenance,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(
                status_code=409,
                detail=f"Drone code '{payload.drone_code}' already exists.",
            ) from exc
        row = conn.execute(
            "SELECT * FROM drones WHERE drone_code = ?",
            (payload.drone_code.upper(),),
        ).fetchone()
    return dict(row)


@router.patch("/{drone_code}")
def update_drone(drone_code: str, payload: DroneUpdate) -> dict:
    """Update drone telemetry, battery level, or operational status."""
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields supplied for update.")

    set_clause = ", ".join(f"{col} = ?" for col in updates)
    values = list(updates.values()) + [drone_code.upper()]

    with db_session() as conn:
        cur = conn.execute(
            f"UPDATE drones SET {set_clause} WHERE drone_code = ?",
            values,
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Drone not found.")
        row = conn.execute(
            "SELECT * FROM drones WHERE drone_code = ?",
            (drone_code.upper(),),
        ).fetchone()
    return dict(row)
