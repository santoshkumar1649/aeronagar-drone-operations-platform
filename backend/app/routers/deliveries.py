"""Controlled medicine-delivery request and simulation workflow."""

import csv
import io
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import db_session
from ..models import Alert, Drone, Mission
from ..schemas import DeliveryAssignment, DeliveryCreate, DeliveryStartRequest, DeliveryStatusUpdate
from .airspace import validate_mission
from .day2_dashboard import get_db
from .day2_missions import DEMO_ROUTE, _assign_drone, _release_drone_if_unused

router = APIRouter(prefix="/deliveries", tags=["Medicine delivery simulation"])
AVAILABLE_DRONE_STATUSES = {"IDLE", "READY", "CHARGING"}


def _decode(value: str | None, fallback):
    try:
        decoded = json.loads(value or "")
        return decoded
    except (TypeError, json.JSONDecodeError):
        return fallback


def _serialize(row) -> dict:
    item = dict(row)
    item["route"] = _decode(item.pop("route_json", "[]"), [])
    item["telemetry"] = _decode(item.pop("telemetry_json", "{}"), {})
    return item


def _get_delivery(delivery_id: int):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM medicine_deliveries WHERE id = ?", (delivery_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Delivery request not found.")
    return row


def _mission_route(mission: Mission) -> list[dict]:
    route = _decode(mission.route_json, [])
    return route if isinstance(route, list) else []


@router.get("")
def list_deliveries() -> list[dict]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM medicine_deliveries ORDER BY id DESC").fetchall()
    return [_serialize(row) for row in rows]


@router.get("/export.csv")
def export_deliveries() -> Response:
    with db_session() as conn:
        rows = conn.execute("SELECT delivery_code, medicine_name, pickup_location, destination_location, priority, status, mission_id, drone_id, operator_name, progress_pct, battery_pct, requested_delivery_time, created_at, updated_at FROM medicine_deliveries ORDER BY id DESC").fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(rows[0].keys() if rows else ["delivery_code", "medicine_name", "status"])
    writer.writerows([tuple(row) for row in rows])
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=medicine-deliveries.csv"})


@router.get("/{delivery_id}")
def get_delivery(delivery_id: int) -> dict:
    return _serialize(_get_delivery(delivery_id))


@router.post("", status_code=201)
def create_delivery(payload: DeliveryCreate, session: Session = Depends(get_db)) -> dict:
    route: list[dict] = []
    if payload.mission_id is not None:
        mission = session.get(Mission, payload.mission_id)
        if not mission:
            raise HTTPException(status_code=404, detail="Linked mission not found.")
        route = _mission_route(mission)
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) AS cnt FROM medicine_deliveries").fetchone()["cnt"]
        code = f"MED-2026-{1001 + int(count)}"
        conn.execute(
            """
            INSERT INTO medicine_deliveries
            (delivery_code, medicine_name, package_description, pickup_location,
             destination_location, recipient_details, priority, requested_delivery_time,
             mission_id, route_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, payload.medicine_name, payload.package_description, payload.pickup_location,
             payload.destination_location, payload.recipient_details, payload.priority,
             payload.requested_delivery_time, payload.mission_id, json.dumps(route)),
        )
        row = conn.execute("SELECT * FROM medicine_deliveries WHERE delivery_code = ?", (code,)).fetchone()
    return _serialize(row)


@router.post("/{delivery_id}/assign")
def assign_delivery(delivery_id: int, payload: DeliveryAssignment, session: Session = Depends(get_db)) -> dict:
    delivery = _get_delivery(delivery_id)
    if delivery["status"] not in {"SCHEDULED", "ASSIGNED"}:
        raise HTTPException(status_code=409, detail="Only scheduled deliveries can be assigned.")
    mission = session.get(Mission, payload.mission_id) if payload.mission_id else None
    if payload.mission_id and not mission:
        raise HTTPException(status_code=404, detail="Mission not found.")
    drone = session.get(Drone, payload.drone_id)
    if not drone:
        raise HTTPException(status_code=404, detail="Drone not found.")
    if drone.status not in AVAILABLE_DRONE_STATUSES:
        raise HTTPException(status_code=409, detail="Drone is unavailable for delivery assignment.")
    if drone.battery_level < 25:
        raise HTTPException(status_code=409, detail="Drone battery is below the default delivery reserve.")
    if mission is None:
        mission = Mission(
            mission_code=f"DEL-{delivery['delivery_code']}",
            title=f"Medicine delivery: {delivery['medicine_name']}",
            mission_type="MEDICINE_DELIVERY",
            status="PENDING",
            priority=delivery["priority"],
            operator_name=payload.operator_name.strip(),
            start_location=delivery["pickup_location"],
            destination=delivery["destination_location"],
            route_json=json.dumps(DEMO_ROUTE),
        )
        session.add(mission)
        session.flush()
    _assign_drone(mission, payload.drone_id, session)
    mission.operator_name = payload.operator_name.strip()
    session.commit()
    route = _mission_route(mission)
    with db_session() as conn:
        conn.execute(
            "UPDATE medicine_deliveries SET mission_id = ?, drone_id = ?, operator_name = ?, route_json = ?, status = 'ASSIGNED', updated_at = datetime('now') WHERE id = ?",
            (mission.id, drone.id, mission.operator_name, json.dumps(route), delivery_id),
        )
        row = conn.execute("SELECT * FROM medicine_deliveries WHERE id = ?", (delivery_id,)).fetchone()
    return _serialize(row)


@router.post("/{delivery_id}/start")
def start_delivery(delivery_id: int, payload: DeliveryStartRequest, session: Session = Depends(get_db)) -> dict:
    delivery = _get_delivery(delivery_id)
    if delivery["status"] not in {"ASSIGNED", "READY_FOR_DEPARTURE"}:
        raise HTTPException(status_code=409, detail="Delivery must be assigned before simulation starts.")
    if not delivery["mission_id"]:
        raise HTTPException(status_code=409, detail="Link a mission before starting delivery simulation.")
    mission = session.get(Mission, delivery["mission_id"])
    if not mission:
        raise HTTPException(status_code=404, detail="Linked mission not found.")
    validation = validate_mission(mission.id, payload, session)
    if validation["result"] == "FAIL":
        raise HTTPException(status_code=409, detail={"message": "Safety validation failed; delivery simulation was not started.", "validation": validation})
    route = _mission_route(mission)
    if not route:
        raise HTTPException(status_code=409, detail="Mission route is required before simulation starts.")
    mission.status = "IN_PROGRESS"
    mission.flight_status = "IN_FLIGHT"
    mission.progress_pct = 0
    mission.simulation_step = 0
    mission.current_latitude = route[0]["lat"]
    mission.current_longitude = route[0]["lng"]
    session.commit()
    telemetry = {"simulated": True, "label": "SIMULATED MEDICINE DELIVERY TELEMETRY - NOT LIVE", "latitude": route[0]["lat"], "longitude": route[0]["lng"], "battery_pct": mission.battery_level, "flight_status": "IN_FLIGHT"}
    with db_session() as conn:
        conn.execute("UPDATE medicine_deliveries SET status = 'IN_TRANSIT', progress_pct = 0, battery_pct = ?, telemetry_json = ?, safety_validation_code = ?, updated_at = datetime('now') WHERE id = ?", (mission.battery_level, json.dumps(telemetry), validation["validation_code"], delivery_id))
        row = conn.execute("SELECT * FROM medicine_deliveries WHERE id = ?", (delivery_id,)).fetchone()
    return _serialize(row)


@router.post("/{delivery_id}/tick")
def advance_delivery(delivery_id: int, session: Session = Depends(get_db)) -> dict:
    delivery = _get_delivery(delivery_id)
    if delivery["status"] != "IN_TRANSIT":
        raise HTTPException(status_code=409, detail="Only in-transit deliveries can be advanced.")
    mission = session.get(Mission, delivery["mission_id"])
    route = _mission_route(mission) if mission else []
    if not mission or len(route) < 2:
        raise HTTPException(status_code=409, detail="Linked mission route is unavailable.")
    next_step = min(mission.simulation_step + 1, len(route) - 1)
    mission.simulation_step = next_step
    mission.progress_pct = round(next_step / (len(route) - 1) * 100)
    mission.current_latitude = route[next_step]["lat"]
    mission.current_longitude = route[next_step]["lng"]
    mission.battery_level = max(20, 100 - mission.progress_pct // 2)
    delivered = next_step == len(route) - 1
    if delivered:
        mission.status = "COMPLETED"
        mission.flight_status = "LANDED"
    session.commit()
    status = "DELIVERED" if delivered else "IN_TRANSIT"
    telemetry = {"simulated": True, "label": "SIMULATED MEDICINE DELIVERY TELEMETRY - NOT LIVE", "latitude": mission.current_latitude, "longitude": mission.current_longitude, "battery_pct": mission.battery_level, "flight_status": mission.flight_status}
    with db_session() as conn:
        conn.execute("UPDATE medicine_deliveries SET status = ?, progress_pct = ?, battery_pct = ?, telemetry_json = ?, updated_at = datetime('now') WHERE id = ?", (status, mission.progress_pct, mission.battery_level, json.dumps(telemetry), delivery_id))
        row = conn.execute("SELECT * FROM medicine_deliveries WHERE id = ?", (delivery_id,)).fetchone()
    return _serialize(row)


@router.post("/{delivery_id}/status")
def update_delivery_status(delivery_id: int, payload: DeliveryStatusUpdate, session: Session = Depends(get_db)) -> dict:
    delivery = _get_delivery(delivery_id)
    if delivery["status"] in {"DELIVERED", "CANCELLED", "FAILED"}:
        raise HTTPException(status_code=409, detail="Completed delivery records cannot be changed.")
    if delivery["mission_id"]:
        mission = session.get(Mission, delivery["mission_id"])
        if mission and payload.status == "FAILED":
            mission.status = "ABORTED"
            mission.flight_status = "GROUND"
            _release_drone_if_unused(mission.assigned_drone_id, session)
            session.commit()
    with db_session() as conn:
        conn.execute("UPDATE medicine_deliveries SET status = ?, failure_reason = ?, updated_at = datetime('now') WHERE id = ?", (payload.status, payload.reason, delivery_id))
        if payload.status == "FAILED":
            conn.execute("INSERT INTO safety_alerts (alert_code, alert_type, severity, zone_id, title, description, latitude, longitude) VALUES (?, 'DELIVERY_FAILURE', 'HIGH', 'DELIVERY', ?, ?, 16.5131, 80.5165)", (f"DEL-{delivery_id}-{int(datetime.now(timezone.utc).timestamp())}", f"Medicine delivery failed: {delivery['delivery_code']}", payload.reason))
        row = conn.execute("SELECT * FROM medicine_deliveries WHERE id = ?", (delivery_id,)).fetchone()
    return _serialize(row)
