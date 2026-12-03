"""Demonstration airspace display, route checks, and mission safety validation."""

import json
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import db_session
from ..models import Alert, Drone, Mission
from ..schemas import AirspaceRouteCheckRequest, MissionSafetyValidationRequest
from ..services.gis_engine import load_geojson, validate_airspace_route
from .day2_dashboard import get_db

router = APIRouter(prefix="/airspace", tags=["Airspace & Flight Safety"])


def _demo_features() -> tuple[list[dict], list[dict]]:
    try:
        features = load_geojson("safety_geofences.geojson").get("features", [])
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return [], [{"geofence_id": "GEOJSON-ERROR", "reason": "Demo GeoJSON could not be loaded."}]
    zones, errors = [], []
    for feature in features:
        properties = feature.get("properties", {})
        geometry = feature.get("geometry", {})
        coordinates = geometry.get("coordinates") if isinstance(geometry, dict) else None
        if geometry.get("type") != "Polygon" or not coordinates or not isinstance(coordinates[0], list) or len(coordinates[0]) < 4:
            errors.append({"geofence_id": properties.get("geofence_id", "UNKNOWN"), "reason": "Invalid demo polygon geometry."})
            continue
        zones.append({
            "geofence_id": properties.get("geofence_id", "UNKNOWN"),
            "name": properties.get("name", "Unnamed demo zone"),
            "category": properties.get("restriction_level", "UNKNOWN"),
            "description": properties.get("reason", "No description available."),
            "max_altitude_m": properties.get("max_altitude_m"),
            "polygon": coordinates[0],
            "demo_data": True,
        })
    return zones, errors


@router.get("/zones")
def list_airspace_zones() -> dict:
    zones, errors = _demo_features()
    return {"zones": zones, "geometry_errors": errors, "demo_data": True, "disclaimer": "Sample zones only; not official DGCA or DigitalSky restrictions."}


def _valid_route(route: list[dict]) -> bool:
    try:
        return len(route) >= 2 and all(isinstance(point, dict) and math.isfinite(float(point["lat"])) and math.isfinite(float(point["lng"])) for point in route)
    except (KeyError, TypeError, ValueError):
        return False


@router.post("/validate-route")
def validate_route(payload: AirspaceRouteCheckRequest) -> dict:
    route = [point.model_dump() for point in payload.waypoints]
    try:
        result = validate_airspace_route(route, payload.altitude_m)
    except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=422, detail="Route or demo GeoJSON geometry is invalid.") from exc
    return {"route": route, "altitude_m": payload.altitude_m, **result, "validated_at": datetime.now(timezone.utc).isoformat()}


def _serialize_validation(row) -> dict:
    item = dict(row)
    item["checks"] = json.loads(item.pop("checks_json", "[]"))
    item["route"] = json.loads(item.pop("route_json", "[]"))
    return item


@router.get("/validations")
def list_validations() -> list[dict]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM flight_validations ORDER BY id DESC").fetchall()
    return [_serialize_validation(row) for row in rows]


@router.post("/missions/{mission_id}/validate")
def validate_mission(mission_id: int, payload: MissionSafetyValidationRequest, session: Session = Depends(get_db)) -> dict:
    mission = session.get(Mission, mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found.")
    drone = session.get(Drone, mission.assigned_drone_id) if mission.assigned_drone_id else None
    checks = []
    def add_check(name: str, status: str, reason: str): checks.append({"name": name, "status": status, "reason": reason})

    required_ok = all([mission.mission_code, mission.title, mission.mission_type, mission.destination])
    add_check("required_mission_information", "PASS" if required_ok else "FAIL", "Required mission fields are present." if required_ok else "Mission code, title, type, and destination are required.")
    operator_ok = bool(mission.operator_name.strip())
    add_check("operator_assignment", "PASS" if operator_ok else "FAIL", "Operator assignment is present." if operator_ok else "No operator is assigned to this mission.")
    try:
        route = json.loads(mission.route_json or "[]")
    except json.JSONDecodeError:
        route = []
    route_ok = _valid_route(route)
    add_check("route_validity", "PASS" if route_ok else "FAIL", "Mission route has at least two valid points." if route_ok else "Mission route is missing or invalid.")
    available_ok = drone is not None and drone.status in {"IDLE", "READY", "CHARGING", "ACTIVE"}
    add_check("drone_availability", "PASS" if available_ok else "FAIL", "Assigned drone is available." if available_ok else "Assigned drone is missing or unavailable.")
    battery = drone.battery_level if drone else 0
    battery_ok = drone is not None and battery >= payload.minimum_battery_pct
    battery_warning = battery_ok and battery < payload.minimum_battery_pct + 15
    add_check("battery_reserve", "WARNING" if battery_warning else "PASS" if battery_ok else "FAIL", f"Battery is {battery}% with minimum {payload.minimum_battery_pct}%.")
    airspace = validate_airspace_route(route, mission.altitude_m) if route_ok else {"result": "FAIL", "restricted_intersections": [], "caution_intersections": [], "geometry_errors": [], "reasons": ["Route must be valid before airspace screening."]}
    airspace_fail = bool(airspace["restricted_intersections"] or airspace.get("no_fly_intersections") or airspace["geometry_errors"])
    add_check("restricted_zone_intersections", "FAIL" if airspace_fail else "PASS", "Restricted/demo geometry conflict detected." if airspace_fail else "No restricted/demo geometry conflict detected.")
    add_check("caution_zone_intersections", "WARNING" if airspace["caution_intersections"] else "PASS", "Caution-zone intersection requires operator review." if airspace["caution_intersections"] else "No caution-zone intersection detected.")
    result = "FAIL" if any(check["status"] == "FAIL" for check in checks) else "WARNING" if any(check["status"] == "WARNING" for check in checks) else "PASS"
    classification = airspace.get("classification", "UNKNOWN")
    if classification == "UNKNOWN":
        classification = "NO-FLY" if airspace.get("no_fly_intersections") else "RESTRICTED" if airspace.get("restricted_intersections") else "CAUTION" if airspace.get("caution_intersections") else "PASS"
    timestamp = datetime.now(timezone.utc).isoformat()
    if result != "PASS":
        severity = "HIGH" if result == "FAIL" else "MEDIUM"
        session.add(Alert(title=f"Mission safety validation {result}: {mission.mission_code}", description="; ".join(check["reason"] for check in checks if check["status"] != "PASS"), severity=severity, status="PENDING"))
        session.commit()
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) AS cnt FROM flight_validations").fetchone()["cnt"]
        code = f"VAL-2026-{601 + int(count)}"
        conn.execute("INSERT INTO flight_validations (validation_code, mission_id, mission_code, drone_id, result, classification, checks_json, route_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (code, mission.id, mission.mission_code, mission.assigned_drone_id, result, classification, json.dumps(checks), json.dumps(route)))
        row = conn.execute("SELECT * FROM flight_validations WHERE validation_code = ?", (code,)).fetchone()
    return {**_serialize_validation(row), "validated_at": timestamp, "airspace": airspace, "disclaimer": "Demonstration safety workflow only. PASS does not guarantee real-world flight safety or regulatory approval."}
