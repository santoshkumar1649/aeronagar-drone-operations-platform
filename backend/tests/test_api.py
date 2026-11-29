"""Integration tests for AeroNagar core backend API."""

import os
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_aeronagar.db"
    os.environ["AERONAGAR_DB_PATH"] = str(db_file)
    os.environ["UPLOAD_DIR"] = str(tmp_path / "uploads")

    # Reload config/database/main with isolated temp database
    import importlib
    from app import config, database, seed, main

    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(seed)
    importlib.reload(main)

    with TestClient(main.app) as test_client:
        yield test_client


def test_health_and_overview(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    overview = client.get("/api/v1/analytics/overview")
    assert overview.status_code == 200
    data = overview.json()
    assert data["fleet"]["total"] == 6
    assert data["construction"]["total_sites"] == 6


def test_day1_foundation_endpoints(client: TestClient):
    assert client.get("/").json()["status"] == "ready"
    assert client.get("/api/health").json()["status"] == "healthy"


def test_day2_database_dashboard_and_drone_crud(client: TestClient):
    dashboard = client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["data_status"] == "DATABASE"
    assert dashboard.json()["drones"]["total"] == 4

    drones = client.get("/api/drones")
    assert drones.status_code == 200
    drone_id = drones.json()[0]["id"]
    assert client.get(f"/api/drones/{drone_id}").status_code == 200

    created = client.post(
        "/api/drones",
        json={"drone_code": "DAY2-TEST", "name": "Test Drone", "model": "Test Model", "status": "IDLE", "battery_level": 88},
    )
    assert created.status_code == 201
    created_id = created.json()["id"]
    updated = client.put(
        f"/api/drones/{created_id}",
        json={"drone_code": "DAY2-TEST", "name": "Updated Drone", "model": "Test Model", "status": "ACTIVE", "battery_level": 77},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "ACTIVE"
    assert client.delete(f"/api/drones/{created_id}").status_code == 204


def test_day2_missions_and_alerts(client: TestClient):
    drones = client.get("/api/drones").json()
    mission = client.post(
        "/api/missions",
        json={"mission_code": "DAY2-MSN-TEST", "title": "Test Survey", "mission_type": "MAPPING", "assigned_drone_id": drones[0]["id"], "start_location": "Start", "destination": "Destination"},
    )
    assert mission.status_code == 201
    assert client.get("/api/missions").status_code == 200
    alerts = client.get("/api/alerts")
    assert alerts.status_code == 200
    assert len(alerts.json()) == 3


def test_drone_lifecycle(client: TestClient):
    list_res = client.get("/api/v1/drones")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 6

    create_res = client.post(
        "/api/v1/drones",
        json={
            "drone_code": "AN-UAV-99",
            "name": "Test-Garuda",
            "model": "DJI Matrice 350 RTK",
            "payload": "RGB Optical",
            "assigned_zone": "Z-GOV-01",
            "battery_pct": 95,
        },
    )
    assert create_res.status_code == 201
    assert create_res.json()["drone_code"] == "AN-UAV-99"

    patch_res = client.patch("/api/v1/drones/AN-UAV-99", json={"battery_pct": 77})
    assert patch_res.status_code == 200
    assert patch_res.json()["battery_pct"] == 77


def test_mission_create_and_status_sync(client: TestClient):
    res = client.post(
        "/api/v1/missions",
        json={
            "title": "Mandadam Corridor Survey",
            "mission_type": "CONSTRUCTION_PROGRESS",
            "zone_id": "Z-MAN-05",
            "drone_code": "AN-UAV-03",
            "altitude_m": 80,
            "speed_mps": 10,
            "waypoints": [
                {"lat": 16.525, "lng": 80.535},
                {"lat": 16.530, "lng": 80.545},
            ],
        },
    )
    assert res.status_code == 201
    mission = res.json()
    assert mission["distance_km"] > 0

    start_res = client.patch(
        f"/api/v1/missions/{mission['mission_code']}/status",
        json={"status": "IN_PROGRESS"},
    )
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "IN_PROGRESS"


def test_construction_and_safety_endpoints(client: TestClient):
    site_res = client.patch(
        "/api/v1/construction/CON-AMR-03",
        json={
            "actual_pct": 60.5,
            "status": "AT_RISK",
            "notes": "Dewatering completed; slope stabilization underway.",
        },
    )
    assert site_res.status_code == 200
    assert site_res.json()["actual_pct"] == 60.5

    alert_res = client.post(
        "/api/v1/safety/alerts",
        json={
            "alert_type": "SITE_HAZARD",
            "severity": "MEDIUM",
            "zone_id": "Z-MAN-05",
            "title": "Crane Boom Swing Zone",
            "description": "Temporary crane operation up to 70m AGL.",
            "latitude": 16.526,
            "longitude": 80.543,
        },
    )
    assert alert_res.status_code == 201
    code = alert_res.json()["alert_code"]

    resolve_res = client.patch(f"/api/v1/safety/alerts/{code}/resolve")
    assert resolve_res.status_code == 200
    assert resolve_res.json()["resolved"] is True
