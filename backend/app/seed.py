"""Idempotent database bootstrap with Amaravati operational sample data."""

import json
import math
from pathlib import Path

from .config import SAMPLE_DATA_DIR
from .database import db_session


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _compute_metrics(waypoints: list[dict], speed_mps: float) -> tuple[float, float]:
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


def _load_json(filename: str) -> list[dict]:
    path = SAMPLE_DATA_DIR / filename
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


SEED_INSPECTIONS = [
    {
        "inspection_code": "INSP-2026-301",
        "mission_code": "MSN-2026-101",
        "zone_id": "Z-SAR-02",
        "asset_name": "Seed Access Road Culvert Span-4",
        "defect_type": "SURFACE_CRACK",
        "severity": "HIGH",
        "confidence": 0.91,
        "summary": "Longitudinal asphalt fissure (approx. 1.4m) detected adjacent to expansion joint.",
        "recommended_action": "Dispatch civil maintenance crew for bitumen crack sealing within 48h.",
        "latitude": 16.4984,
        "longitude": 80.5289,
        "status": "OPEN",
    },
    {
        "inspection_code": "INSP-2026-302",
        "mission_code": "MSN-2026-102",
        "zone_id": "Z-KRF-03",
        "asset_name": "Krishna Embankment Gabion Wall B2",
        "defect_type": "WATERLOGGING_EROSION",
        "severity": "CRITICAL",
        "confidence": 0.94,
        "summary": "Sub-base moisture pooling and toe scour observed along northern flood embankment.",
        "recommended_action": "Halt heavy equipment near Sector-B2 and reinforce rock riprap drainage.",
        "latitude": 16.5458,
        "longitude": 80.5162,
        "status": "OPEN",
    },
    {
        "inspection_code": "INSP-2026-303",
        "mission_code": "MSN-2026-105",
        "zone_id": "Z-NEL-06",
        "asset_name": "Nelapadu Judicial Plaza East Facade",
        "defect_type": "SCAFFOLD_ANOMALY",
        "severity": "MEDIUM",
        "confidence": 0.85,
        "summary": "Unsecured upper-deck guardrail gap flagged on level-5 scaffolding bay.",
        "recommended_action": "Notify site safety officer to verify harness tie-off and toe-board lock.",
        "latitude": 16.5068,
        "longitude": 80.4894,
        "status": "ACKNOWLEDGED",
    },
]

SEED_ALERTS = [
    {
        "alert_code": "SAF-2026-201",
        "alert_type": "WEATHER_WIND",
        "severity": "HIGH",
        "zone_id": "Z-KRF-03",
        "drone_code": "AN-UAV-02",
        "title": "Riverine Crosswind Gusts (11.2 m/s)",
        "description": "Anemometer telemetry indicates gusts approaching 12 m/s ceiling along Krishna Riverfront.",
        "latitude": 16.5450,
        "longitude": 80.5180,
        "resolved": 0,
    },
    {
        "alert_code": "SAF-2026-202",
        "alert_type": "BATTERY_LOW",
        "severity": "MEDIUM",
        "zone_id": "Z-NEL-06",
        "drone_code": "AN-UAV-04",
        "title": "UAV-04 Return-to-Home Battery Reserve",
        "description": "AN-UAV-04 docked at Nelapadu pad with 38% battery; fast-charge cycle active.",
        "latitude": 16.5062,
        "longitude": 80.4898,
        "resolved": 0,
    },
    {
        "alert_code": "SAF-2026-203",
        "alert_type": "GEOFENCE_PROXIMITY",
        "severity": "LOW",
        "zone_id": "Z-GOV-01",
        "drone_code": "AN-UAV-05",
        "title": "Secretariat VIP Buffer Boundary Advisory",
        "description": "Completed survey perimeter approached within 80m of Secretariat No-Fly Core without breach.",
        "latitude": 16.5138,
        "longitude": 80.5128,
        "resolved": 1,
    },
]


def seed_database(db_path: Path | None = None) -> None:
    """Populate initial Amaravati operational records if tables are empty."""
    with db_session(db_path) as conn:
        drone_count = conn.execute("SELECT COUNT(*) FROM drones").fetchone()[0]
        if drone_count == 0:
            for drone in _load_json("drone_fleet.json"):
                conn.execute(
                    """
                    INSERT INTO drones (
                        drone_code, name, model, payload, status, battery_pct,
                        flight_hours, max_wind_mps, assigned_zone, latitude,
                        longitude, altitude_m, last_maintenance
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        drone["drone_code"],
                        drone["name"],
                        drone["model"],
                        drone["payload"],
                        drone["status"],
                        drone["battery_pct"],
                        drone["flight_hours"],
                        drone["max_wind_mps"],
                        drone["assigned_zone"],
                        drone["latitude"],
                        drone["longitude"],
                        drone["altitude_m"],
                        drone["last_maintenance"],
                    ),
                )

        mission_count = conn.execute("SELECT COUNT(*) FROM missions").fetchone()[0]
        if mission_count == 0:
            for mission in _load_json("missions_sample.json"):
                wps = mission["waypoints"]
                dist_km, est_min = _compute_metrics(wps, mission["speed_mps"])
                conn.execute(
                    """
                    INSERT INTO missions (
                        mission_code, title, mission_type, zone_id, drone_code,
                        status, altitude_m, speed_mps, scheduled_at, progress_pct,
                        waypoints_json, distance_km, estimated_duration_min, geofence_clearance
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'CLEARED')
                    """,
                    (
                        mission["mission_code"],
                        mission["title"],
                        mission["mission_type"],
                        mission["zone_id"],
                        mission["drone_code"],
                        mission["status"],
                        mission["altitude_m"],
                        mission["speed_mps"],
                        mission["scheduled_at"],
                        mission["progress_pct"],
                        json.dumps(wps),
                        dist_km,
                        est_min,
                    ),
                )

        site_count = conn.execute("SELECT COUNT(*) FROM construction_sites").fetchone()[0]
        if site_count == 0:
            for site in _load_json("construction_sites.json"):
                conn.execute(
                    """
                    INSERT INTO construction_sites (
                        site_code, name, zone_id, category, contractor,
                        planned_pct, actual_pct, budget_crore, status,
                        target_date, latitude, longitude, last_survey_date, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        site["site_code"],
                        site["name"],
                        site["zone_id"],
                        site["category"],
                        site["contractor"],
                        site["planned_pct"],
                        site["actual_pct"],
                        site["budget_crore"],
                        site["status"],
                        site["target_date"],
                        site["latitude"],
                        site["longitude"],
                        site["last_survey_date"],
                        site["notes"],
                    ),
                )

        insp_count = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
        if insp_count == 0:
            for insp in SEED_INSPECTIONS:
                conn.execute(
                    """
                    INSERT INTO inspections (
                        inspection_code, mission_code, zone_id, asset_name,
                        defect_type, severity, confidence, summary,
                        recommended_action, latitude, longitude, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        insp["inspection_code"],
                        insp["mission_code"],
                        insp["zone_id"],
                        insp["asset_name"],
                        insp["defect_type"],
                        insp["severity"],
                        insp["confidence"],
                        insp["summary"],
                        insp["recommended_action"],
                        insp["latitude"],
                        insp["longitude"],
                        insp["status"],
                    ),
                )

        alert_count = conn.execute("SELECT COUNT(*) FROM safety_alerts").fetchone()[0]
        if alert_count == 0:
            for alert in SEED_ALERTS:
                conn.execute(
                    """
                    INSERT INTO safety_alerts (
                        alert_code, alert_type, severity, zone_id, drone_code,
                        title, description, latitude, longitude, resolved
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        alert["alert_code"],
                        alert["alert_type"],
                        alert["severity"],
                        alert["zone_id"],
                        alert["drone_code"],
                        alert["title"],
                        alert["description"],
                        alert["latitude"],
                        alert["longitude"],
                        alert["resolved"],
                    ),
                )
