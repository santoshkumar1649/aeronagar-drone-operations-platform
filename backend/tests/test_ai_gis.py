"""Tests for AeroNagar AI aerial inspection engine and GIS geofence validator."""

import importlib
import os
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(tmp_path: Path):
    os.environ["AERONAGAR_DB_PATH"] = str(tmp_path / "test_aigis.db")
    os.environ["UPLOAD_DIR"] = str(tmp_path / "uploads")

    from app import config, database, seed, main
    from app.routers import inspections, missions, gis

    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(seed)
    importlib.reload(inspections)
    importlib.reload(missions)
    importlib.reload(gis)
    importlib.reload(main)

    with TestClient(main.app) as test_client:
        yield test_client


def test_gis_geojson_and_corridor_checks(client: TestClient):
    zones_res = client.get("/api/v1/gis/zones")
    assert zones_res.status_code == 200
    assert len(zones_res.json()["features"]) == 6

    gf_res = client.get("/api/v1/gis/geofences")
    assert gf_res.status_code == 200
    assert len(gf_res.json()["features"]) == 4

    # Point directly inside Secretariat NO_FLY core (16.5165, 80.5165)
    blocked = client.post(
        "/api/v1/gis/check-corridor",
        json={
            "altitude_m": 60,
            "wind_mps": 5.0,
            "battery_pct": 90,
            "waypoints": [
                {"lat": 16.512, "lng": 80.510},
                {"lat": 16.5165, "lng": 80.5165},
            ],
        },
    )
    assert blocked.status_code == 200
    assert blocked.json()["clearance"] == "BLOCKED_NO_FLY"
    assert blocked.json()["approved"] is False

    # Mission creation crossing NO_FLY core should be rejected with 422
    msn_res = client.post(
        "/api/v1/missions",
        json={
            "title": "Unauthorized Core Overflight",
            "mission_type": "GEOSPATIAL_MAPPING",
            "zone_id": "Z-GOV-01",
            "drone_code": "AN-UAV-05",
            "altitude_m": 75,
            "speed_mps": 8,
            "waypoints": [
                {"lat": 16.5165, "lng": 80.5165},
                {"lat": 16.5180, "lng": 80.5180},
            ],
        },
    )
    assert msn_res.status_code == 422


def test_ai_sample_and_upload_inspection(client: TestClient):
    samples_res = client.get("/api/v1/inspections/samples")
    assert samples_res.status_code == 200
    samples = samples_res.json()
    assert len(samples) == 3

    # Analyze thermal sample
    thermal_res = client.post(
        "/api/v1/inspections/analyze-sample/rayapudi_substation_thermal.png",
        params={"zone_id": "Z-RAY-04", "asset_name": "Rayapudi Transformer Bay"},
    )
    assert thermal_res.status_code == 201
    thermal_data = thermal_res.json()
    assert thermal_data["defect_type"] == "THERMAL_HOTSPOT"
    assert len(thermal_data["detections"]) >= 1
    assert thermal_data["annotated_url"].startswith("/media/annotated/")

    # Verify annotated media file is served
    img_res = client.get(thermal_data["annotated_url"])
    assert img_res.status_code == 200
    assert img_res.headers["content-type"].startswith("image/")

    # Analyze road crack and river seepage samples
    crack_res = client.post("/api/v1/inspections/analyze-sample/seed_access_road_crack.png")
    assert crack_res.status_code == 201
    assert crack_res.json()["defect_type"] == "SURFACE_CRACK"

    river_res = client.post("/api/v1/inspections/analyze-sample/krishna_embankment_seepage.png")
    assert river_res.status_code == 201
    assert river_res.json()["defect_type"] == "WATERLOGGING_EROSION"
