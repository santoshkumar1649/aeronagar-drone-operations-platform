"""Safety alerts and compliance incident management endpoints."""

from fastapi import APIRouter, HTTPException, Query

from ..database import db_session
from ..schemas import SafetyAlertCreate


router = APIRouter(prefix="/safety", tags=["Safety"])


@router.get("/alerts")
def list_safety_alerts(resolved: bool | None = Query(default=None)) -> list[dict]:
    """Return safety, weather, battery, and airspace compliance alerts."""
    query = "SELECT * FROM safety_alerts WHERE 1=1"
    params: list[int] = []
    if resolved is not None:
        query += " AND resolved = ?"
        params.append(1 if resolved else 0)
    query += " ORDER BY resolved ASC, id DESC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["resolved"] = bool(item["resolved"])
        items.append(item)
    return items


@router.post("/alerts", status_code=201)
def create_safety_alert(payload: SafetyAlertCreate) -> dict:
    """Log a new airspace, site safety, or drone hazard alert."""
    with db_session() as conn:
        count_row = conn.execute("SELECT COUNT(*) AS cnt FROM safety_alerts").fetchone()
        alert_code = f"SAF-2026-{201 + int(count_row['cnt'])}"
        conn.execute(
            """
            INSERT INTO safety_alerts (
                alert_code, alert_type, severity, zone_id, drone_code,
                title, description, latitude, longitude, resolved
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                alert_code,
                payload.alert_type.upper(),
                payload.severity,
                payload.zone_id,
                payload.drone_code.upper() if payload.drone_code else None,
                payload.title,
                payload.description,
                payload.latitude,
                payload.longitude,
            ),
        )
        row = conn.execute(
            "SELECT * FROM safety_alerts WHERE alert_code = ?",
            (alert_code,),
        ).fetchone()
    item = dict(row)
    item["resolved"] = bool(item["resolved"])
    return item


@router.patch("/alerts/{alert_code}/resolve")
def resolve_safety_alert(alert_code: str) -> dict:
    """Mark a safety alert as resolved."""
    with db_session() as conn:
        cur = conn.execute(
            "UPDATE safety_alerts SET resolved = 1 WHERE alert_code = ?",
            (alert_code.upper(),),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Safety alert not found.")
        row = conn.execute(
            "SELECT * FROM safety_alerts WHERE alert_code = ?",
            (alert_code.upper(),),
        ).fetchone()
    item = dict(row)
    item["resolved"] = bool(item["resolved"])
    return item
