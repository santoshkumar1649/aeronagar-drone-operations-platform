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
    from app import config, database, day2_seed, models, seed, main
    from app.routers import day2_alerts, day2_dashboard, day2_drones, day2_missions, deliveries, reports

    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(models)
    importlib.reload(seed)
    importlib.reload(day2_seed)
    importlib.reload(day2_dashboard)
    importlib.reload(day2_alerts)
    importlib.reload(day2_drones)
    importlib.reload(day2_missions)
    importlib.reload(deliveries)
    importlib.reload(reports)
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
    created_drone = client.post(
        "/api/drones",
        json={"drone_code": "DAY2-MSN-DRONE", "name": "Mission Test Drone", "model": "Test Model", "status": "IDLE", "battery_level": 90},
    )
    assert created_drone.status_code == 201
    mission = client.post(
        "/api/missions",
        json={"mission_code": "DAY2-MSN-TEST", "title": "Test Survey", "mission_type": "MAPPING", "assigned_drone_id": created_drone.json()["id"], "start_location": "Start", "destination": "Destination"},
    )
    assert mission.status_code == 201
    assert client.get("/api/missions").status_code == 200
    alerts = client.get("/api/alerts")
    assert alerts.status_code == 200
    assert len(alerts.json()) == 3


def test_day3_mission_assignment_lifecycle_and_simulation(client: TestClient):
    maintenance_drone = client.get("/api/drones").json()[2]
    unavailable_mission = client.post(
        "/api/missions",
        json={"mission_code": "DAY3-MSN-UNAVAILABLE", "title": "Unavailable Drone Test", "mission_type": "MAPPING", "start_location": "Start", "destination": "Destination"},
    )
    assert unavailable_mission.status_code == 201
    assert client.post(f"/api/missions/{unavailable_mission.json()['id']}/assign", json={"drone_id": maintenance_drone["id"]}).status_code == 409

    drone = client.post(
        "/api/drones",
        json={"drone_code": "DAY3-MSN-DRONE", "name": "Simulation Drone", "model": "Test Model", "status": "IDLE", "battery_level": 95},
    ).json()
    mission = client.post(
        "/api/missions",
        json={"mission_code": "DAY3-MSN-001", "title": "Amaravati Route Simulation", "mission_type": "SURVEY", "priority": "HIGH", "start_location": "Government Complex", "destination": "Riverfront"},
    )
    assert mission.status_code == 201
    mission_id = mission.json()["id"]

    assigned = client.post(f"/api/missions/{mission_id}/assign", json={"drone_id": drone["id"]})
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "ASSIGNED"
    assert assigned.json()["telemetry"]["simulated"] is True

    in_progress = client.patch(f"/api/missions/{mission_id}/status", json={"status": "IN_PROGRESS"})
    assert in_progress.status_code == 200
    assert in_progress.json()["status"] == "IN_PROGRESS"

    for _ in range(3):
        simulated = client.post(f"/api/missions/{mission_id}/simulate")
        assert simulated.status_code == 200
    completed = client.get(f"/api/missions/{mission_id}")
    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"
    assert completed.json()["progress_pct"] == 100
    assert client.get("/api/dashboard").json()["missions"]["completed"] == 2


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


def test_mission_assignment_details_delete_and_drone_release(client: TestClient):
    drone = client.post("/api/drones", json={"drone_code": "SYNC-01", "name": "Sync Drone", "model": "Test", "status": "IDLE", "battery_level": 90}).json()
    mission_response = client.post("/api/missions", json={"mission_code": "SYNC-MSN-01", "title": "Sync route", "mission_type": "SURVEY", "start_location": "Start", "destination": "Destination"})
    assert mission_response.status_code == 201, mission_response.text
    mission = mission_response.json()
    assigned = client.post(f"/api/missions/{mission['id']}/assign", json={"drone_id": drone["id"]})
    assert assigned.status_code == 200
    details = client.get(f"/api/drones/{drone['id']}/details")
    assert details.status_code == 200
    assert details.json()["assigned_mission"]["mission_code"] == "SYNC-MSN-01"
    for _ in range(4):
        completed = client.post(f"/api/missions/{mission['id']}/simulate")
        assert completed.status_code == 200
    assert client.get(f"/api/drones/{drone['id']}").json()["status"] == "IDLE"
    assert client.delete(f"/api/missions/{mission['id']}").status_code == 204
    assert client.get(f"/api/missions/{mission['id']}").status_code == 404


def test_reports_summary_breakdowns_and_exports(client: TestClient):
    summary = client.get("/api/v1/reports/summary")
    assert summary.status_code == 200
    body = summary.json()
    assert body["data_source"] == "Persisted application records"
    assert set(("total", "available", "assigned", "inactive")) <= body["drones"].keys()
    assert set(("total", "pending", "assigned", "in_progress", "completed", "cancelled")) <= body["missions"].keys()
    assert set(("total", "scheduled", "in_transit", "delivered", "failed", "cancelled")) <= body["deliveries"].keys()
    assert set(("pass", "caution", "restricted", "no_fly")) <= body["safety_validations"].keys()
    assert isinstance(body["recent_activity"], list)
    for dataset in ("deliveries", "missions", "inspections", "comparisons", "validations"):
        export = client.get(f"/api/v1/reports/export/{dataset}.csv")
        assert export.status_code == 200
        assert export.headers["content-type"].startswith("text/csv")
        assert "attachment" in export.headers["content-disposition"]
        assert export.text.splitlines()[0]

    delivery_export = client.get("/api/v1/deliveries/export.csv")
    assert delivery_export.status_code == 200
    assert delivery_export.headers["content-type"].startswith("text/csv")
    assert delivery_export.text.splitlines()[0].startswith("delivery_code,")
