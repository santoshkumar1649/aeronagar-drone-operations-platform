"""Persisted operational summaries and CSV exports."""

import csv
import io

from fastapi import APIRouter, HTTPException, Response

from ..database import db_session

router = APIRouter(prefix="/reports", tags=["Reports"])


def _count(rows, values):
    return sum(row["status"] in values for row in rows)


def _validation_classification(row):
    classification = (row["classification"] or "UNKNOWN").upper()
    if classification != "UNKNOWN":
        return classification
    return {"PASS": "PASS", "WARNING": "CAUTION", "FAIL": "RESTRICTED"}.get(row["result"], "UNKNOWN")


@router.get("/summary")
def report_summary() -> dict:
    with db_session() as conn:
        drones = conn.execute("SELECT drone_code, status, battery_pct FROM drones").fetchall()
        missions = conn.execute("SELECT status, drone_code FROM missions").fetchall()
        deliveries = conn.execute("SELECT status, priority FROM medicine_deliveries").fetchall()
        inspections = conn.execute("SELECT severity, status FROM inspections").fetchall()
        projects = conn.execute("SELECT status FROM construction_sites").fetchall()
        comparisons = conn.execute("SELECT id FROM construction_comparisons").fetchall()
        validations = conn.execute("SELECT result, classification FROM flight_validations").fetchall()
        activity = conn.execute("""
            SELECT type, code, title, status, created_at FROM (
                SELECT 'Delivery' AS type, delivery_code AS code, medicine_name AS title, status, created_at FROM medicine_deliveries
                UNION ALL SELECT 'Mission', mission_code, title, status, created_at FROM mission_registry
                UNION ALL SELECT 'Inspection', inspection_code, asset_name, status, created_at FROM inspections
                UNION ALL SELECT 'Comparison', comparison_code, site_code, analysis_engine, created_at FROM construction_comparisons
                UNION ALL SELECT 'Validation', validation_code, mission_code, result, created_at FROM flight_validations
            ) ORDER BY created_at DESC LIMIT 10
        """).fetchall()

    active_mission_statuses = {"PLANNED", "PENDING", "ASSIGNED", "ACTIVE", "IN_PROGRESS"}
    assigned_codes = {row["drone_code"] for row in missions if row["drone_code"] and row["status"] in active_mission_statuses}
    available_statuses = {"READY", "IDLE", "CHARGING"}
    available = sum(row["status"] in available_statuses and row["drone_code"] not in assigned_codes for row in drones)
    assigned = sum(row["drone_code"] in assigned_codes for row in drones)
    inactive = len(drones) - available - assigned
    validation_counts = {key: 0 for key in ("PASS", "CAUTION", "RESTRICTED", "NO-FLY", "UNKNOWN")}
    for row in validations:
        classification = _validation_classification(row)
        validation_counts[classification] = validation_counts.get(classification, 0) + 1

    mission_stats = {
        "total": len(missions), "pending": _count(missions, {"PENDING", "PLANNED"}),
        "assigned": _count(missions, {"ASSIGNED"}), "in_progress": _count(missions, {"IN_PROGRESS", "ACTIVE"}),
        "completed": _count(missions, {"COMPLETED"}), "cancelled": _count(missions, {"CANCELLED", "ABORTED"}),
    }
    mission_stats["active"] = mission_stats["in_progress"]
    delivery_stats = {
        "total": len(deliveries), "scheduled": _count(deliveries, {"SCHEDULED"}),
        "assigned": _count(deliveries, {"ASSIGNED", "READY_FOR_DEPARTURE"}), "in_transit": _count(deliveries, {"IN_TRANSIT"}),
        "delivered": _count(deliveries, {"DELIVERED"}), "failed": _count(deliveries, {"FAILED"}),
        "cancelled": _count(deliveries, {"CANCELLED"}),
    }
    delivery_stats.update({"active": delivery_stats["assigned"] + delivery_stats["in_transit"], "completed": delivery_stats["delivered"]})
    inspection_stats = {
        "total": len(inspections), "open": sum(row["status"] != "RESOLVED" for row in inspections),
        "acknowledged": _count(inspections, {"ACKNOWLEDGED"}), "resolved": _count(inspections, {"RESOLVED"}),
        "high_or_critical": sum(row["severity"] in {"HIGH", "CRITICAL"} for row in inspections),
        "critical": sum(row["severity"] == "CRITICAL" for row in inspections), "high": sum(row["severity"] == "HIGH" for row in inspections),
        "medium": sum(row["severity"] == "MEDIUM" for row in inspections), "low": sum(row["severity"] == "LOW" for row in inspections),
    }
    project_stats = {"total": len(projects), "on_track": _count(projects, {"ON_TRACK"}), "ahead": _count(projects, {"AHEAD"}), "at_risk": _count(projects, {"AT_RISK"}), "delayed": _count(projects, {"DELAYED"})}
    return {
        "drones": {"total": len(drones), "available": available, "assigned": assigned, "inactive": inactive, "average_battery_pct": round(sum(row["battery_pct"] for row in drones) / max(len(drones), 1), 1)},
        "missions": mission_stats,
        "deliveries": delivery_stats,
        "inspections": inspection_stats,
        "construction_projects": project_stats,
        "construction_comparisons": {"total": len(comparisons)},
        "safety_validations": {"total": len(validations), "pass": validation_counts["PASS"], "caution": validation_counts["CAUTION"], "restricted": validation_counts["RESTRICTED"], "no_fly": validation_counts["NO-FLY"], "unknown": validation_counts["UNKNOWN"], "warning": validation_counts["CAUTION"], "fail": validation_counts["RESTRICTED"] + validation_counts["NO-FLY"]},
        "recent_activity": [dict(row) for row in activity],
        "data_source": "Persisted application records",
    }


@router.get("/export/{dataset}.csv")
def export_report(dataset: str) -> Response:
    queries = {
        "deliveries": "SELECT delivery_code, medicine_name, priority, status, mission_id, drone_id, operator_name, progress_pct, battery_pct, requested_delivery_time, created_at, updated_at FROM medicine_deliveries ORDER BY id DESC",
        "missions": "SELECT mission_code, title, mission_type, status, priority, assigned_drone_id, operator_name, start_location, destination, progress_pct, created_at FROM mission_registry ORDER BY id DESC",
        "inspections": "SELECT inspection_code, mission_code, asset_name, defect_type, severity, confidence, status, created_at FROM inspections ORDER BY id DESC",
        "comparisons": "SELECT comparison_code, site_code, before_date, after_date, analysis_engine, metrics_json, created_at FROM construction_comparisons ORDER BY id DESC",
        "validations": "SELECT validation_code, mission_code, drone_id, result, classification, checks_json, created_at FROM flight_validations ORDER BY id DESC",
    }
    if dataset not in queries:
        raise HTTPException(status_code=404, detail="Unknown report dataset.")
    with db_session() as conn:
        rows = conn.execute(queries[dataset]).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(rows[0].keys() if rows else ["dataset", "records"])
    writer.writerows([tuple(row) for row in rows])
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=aeronagar-{dataset}.csv"})
