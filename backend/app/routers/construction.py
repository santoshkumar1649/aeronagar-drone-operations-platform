"""Amaravati construction progress tracking endpoints."""

from datetime import date
from fastapi import APIRouter, HTTPException, Query

from ..database import db_session
from ..schemas import ConstructionSiteUpdate


router = APIRouter(prefix="/construction", tags=["Construction"])


@router.get("")
def list_construction_sites(zone_id: str | None = Query(default=None)) -> list[dict]:
    """List Amaravati infrastructure construction sites and progress metrics."""
    query = "SELECT * FROM construction_sites WHERE 1=1"
    params: list[str] = []
    if zone_id:
        query += " AND zone_id = ?"
        params.append(zone_id)
    query += " ORDER BY site_code ASC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["variance_pct"] = round(item["actual_pct"] - item["planned_pct"], 1)
        result.append(item)
    return result


@router.patch("/{site_code}")
def update_construction_site(site_code: str, payload: ConstructionSiteUpdate) -> dict:
    """Update actual completion percentage and aerial survey notes for a site."""
    survey_date = payload.last_survey_date or date.today().isoformat()
    with db_session() as conn:
        cur = conn.execute(
            """
            UPDATE construction_sites
            SET actual_pct = ?, status = ?, notes = ?, last_survey_date = ?
            WHERE site_code = ?
            """,
            (
                payload.actual_pct,
                payload.status,
                payload.notes,
                survey_date,
                site_code.upper(),
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Construction site not found.")
        row = conn.execute(
            "SELECT * FROM construction_sites WHERE site_code = ?",
            (site_code.upper(),),
        ).fetchone()
    item = dict(row)
    item["variance_pct"] = round(item["actual_pct"] - item["planned_pct"], 1)
    return item
