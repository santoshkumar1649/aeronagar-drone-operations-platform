"""Preliminary, demonstrative boundary-analysis endpoints."""

import json
from typing import Any

from fastapi import APIRouter, HTTPException

from ..database import db_session
from ..schemas import BoundaryAnalysisCreate
from ..services.boundary_analyzer import analyze_boundary
from ..services.gis_engine import load_geojson


router = APIRouter(prefix="/encroachment", tags=["Preliminary Boundary Analysis"])


def _polygon_for_feature(feature: dict) -> list[list[float]]:
    return feature.get("geometry", {}).get("coordinates", [[]])[0]


@router.get("/boundaries")
def list_demo_boundaries() -> list[dict[str, Any]]:
    features = load_geojson("amaravati_zones.geojson").get("features", [])
    return [
        {
            "boundary_id": feature.get("properties", {}).get("zone_id"),
            "name": feature.get("properties", {}).get("name"),
            "polygon": _polygon_for_feature(feature),
            "source": "AeroNagar sample GeoJSON boundary",
            "preliminary": True,
        }
        for feature in features
    ]


@router.get("/analyses")
def list_boundary_analyses() -> list[dict]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM boundary_analyses ORDER BY id DESC").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["result"] = json.loads(item.pop("result_json"))
        item["authorized_polygon"] = json.loads(item.pop("authorized_polygon_json"))
        item["observed_polygon"] = json.loads(item.pop("observed_polygon_json"))
        result.append(item)
    return result


@router.post("/analyze", status_code=201)
def create_boundary_analysis(payload: BoundaryAnalysisCreate) -> dict:
    authorized = payload.authorized_polygon
    if payload.boundary_id:
        matches = [item for item in list_demo_boundaries() if item["boundary_id"] == payload.boundary_id]
        if not matches:
            raise HTTPException(status_code=404, detail="Demo boundary not found.")
        authorized = matches[0]["polygon"]
    result = analyze_boundary(authorized, payload.observed_polygon)
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) AS cnt FROM boundary_analyses").fetchone()["cnt"]
        code = f"BND-2026-{401 + int(count)}"
        conn.execute(
            """INSERT INTO boundary_analyses (
                analysis_code, boundary_id, asset_name, authorized_polygon_json,
                observed_polygon_json, result_json, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (code, payload.boundary_id, payload.asset_name, json.dumps(authorized), json.dumps(payload.observed_polygon), json.dumps(result), result["status"]),
        )
        row = conn.execute("SELECT * FROM boundary_analyses WHERE analysis_code = ?", (code,)).fetchone()
    item = dict(row)
    item["result"] = json.loads(item.pop("result_json"))
    item["authorized_polygon"] = json.loads(item.pop("authorized_polygon_json"))
    item["observed_polygon"] = json.loads(item.pop("observed_polygon_json"))
    return item
