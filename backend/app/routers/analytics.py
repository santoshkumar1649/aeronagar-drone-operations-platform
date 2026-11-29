"""Executive operational analytics and KPI aggregation endpoints."""

from fastapi import APIRouter

from ..database import db_session


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def get_overview_analytics() -> dict:
    """Aggregate fleet readiness, mission stats, inspection severity, construction & safety KPIs."""
    with db_session() as conn:
        drones = conn.execute("SELECT status, battery_pct, flight_hours FROM drones").fetchall()
        missions = conn.execute("SELECT status, distance_km FROM missions").fetchall()
        inspections = conn.execute("SELECT severity, status, defect_type FROM inspections").fetchall()
        sites = conn.execute("SELECT planned_pct, actual_pct, status, budget_crore FROM construction_sites").fetchall()
        alerts = conn.execute("SELECT severity, resolved FROM safety_alerts").fetchall()

    avg_battery = round(sum(d["battery_pct"] for d in drones) / max(len(drones), 1), 1)
    total_flight_hours = round(sum(d["flight_hours"] for d in drones), 1)
    active_drones = sum(1 for d in drones if d["status"] == "ACTIVE")
    ready_drones = sum(1 for d in drones if d["status"] == "READY")

    active_missions = sum(1 for m in missions if m["status"] == "IN_PROGRESS")
    completed_missions = sum(1 for m in missions if m["status"] == "COMPLETED")
    total_distance_km = round(sum(m["distance_km"] for m in missions), 2)

    open_inspections = sum(1 for i in inspections if i["status"] != "RESOLVED")
    critical_defects = sum(
        1 for i in inspections if i["severity"] in ("HIGH", "CRITICAL") and i["status"] != "RESOLVED"
    )

    avg_planned = round(sum(s["planned_pct"] for s in sites) / max(len(sites), 1), 1)
    avg_actual = round(sum(s["actual_pct"] for s in sites) / max(len(sites), 1), 1)
    delayed_sites = sum(1 for s in sites if s["status"] in ("DELAYED", "AT_RISK"))

    unresolved_alerts = sum(1 for a in alerts if not a["resolved"])

    severity_breakdown: dict[str, int] = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for row in inspections:
        sev = row["severity"]
        severity_breakdown[sev] = severity_breakdown.get(sev, 0) + 1

    return {
        "city": "Amaravati, Andhra Pradesh",
        "fleet": {
            "total": len(drones),
            "active": active_drones,
            "ready": ready_drones,
            "avg_battery_pct": avg_battery,
            "total_flight_hours": total_flight_hours,
        },
        "missions": {
            "total": len(missions),
            "in_progress": active_missions,
            "completed": completed_missions,
            "total_corridor_km": total_distance_km,
        },
        "inspections": {
            "total": len(inspections),
            "open": open_inspections,
            "high_or_critical": critical_defects,
            "severity_breakdown": severity_breakdown,
        },
        "construction": {
            "total_sites": len(sites),
            "avg_planned_pct": avg_planned,
            "avg_actual_pct": avg_actual,
            "delayed_or_at_risk": delayed_sites,
        },
        "safety": {
            "total_alerts": len(alerts),
            "unresolved_alerts": unresolved_alerts,
        },
    }
