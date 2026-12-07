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

    from app import config, database, day2_seed, models, seed, main
    from app.routers import airspace, construction, day2_alerts, day2_dashboard, day2_drones, day2_missions, deliveries, encroachment, inspections, missions, gis, reports

    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(models)
    importlib.reload(seed)
    importlib.reload(day2_seed)
    importlib.reload(day2_dashboard)
    importlib.reload(day2_alerts)
    importlib.reload(day2_drones)
    importlib.reload(day2_missions)
    importlib.reload(inspections)
    importlib.reload(construction)
    importlib.reload(encroachment)
    importlib.reload(airspace)
    importlib.reload(deliveries)
    importlib.reload(reports)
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
    assert thermal_data["defect_type"] == "NO_OBJECTS_DETECTED"
    assert thermal_data["detections"] == []
    assert thermal_data["confidence"] == 0.0
    assert thermal_data["metrics"]["engine_status"] == "YOLO26 READY"
    assert thermal_data["metrics"]["model_variant"] == "YOLO26n"
    assert thermal_data["metrics"]["detection_engine"] == "Ultralytics YOLO26"
    assert thermal_data["metrics"]["device"] == "cpu"
    assert thermal_data["metrics"]["total_detection_count"] == 0
    assert thermal_data["metrics"]["per_class_detection_counts"] == {}
    assert thermal_data["annotated_url"].startswith("/media/annotated/")

    # Verify annotated media file is served
    img_res = client.get(thermal_data["annotated_url"])
    assert img_res.status_code == 200
    assert img_res.headers["content-type"].startswith("image/")

    # Analyze road crack and river seepage samples
    crack_res = client.post("/api/v1/inspections/analyze-sample/seed_access_road_crack.png")
    assert crack_res.status_code == 201
    crack_data = crack_res.json()
    assert crack_data["defect_type"] == "airplane"
    assert crack_data["metrics"]["detection_engine"] == "Ultralytics YOLO26"
    assert crack_data["metrics"]["total_detection_count"] == len(crack_data["detections"])
    assert crack_data["detections"]
    assert crack_data["detections"][0]["class_name"] == "airplane"
    assert all(0.0 <= detection["confidence"] <= 1.0 for detection in crack_data["detections"])
    assert all(len(detection["bbox"]) == 4 for detection in crack_data["detections"])

    river_res = client.post("/api/v1/inspections/analyze-sample/krishna_embankment_seepage.png")
    assert river_res.status_code == 201
    river_data = river_res.json()
    assert river_data["defect_type"] == "frisbee"
    assert river_data["metrics"]["detection_engine"] == "Ultralytics YOLO26"
    assert river_data["metrics"]["total_detection_count"] == len(river_data["detections"])
    assert river_data["detections"]
    assert river_data["detections"][0]["class_name"] == "frisbee"


def test_pillow_heuristic_fallback_remains_explicit(monkeypatch, tmp_path: Path):
    from app.services import ai_inspector

    sample_path = Path(__file__).resolve().parent.parent.parent / "sample-data" / "sample_images" / "seed_access_road_crack.png"
    annotated_path = tmp_path / "fallback-annotated.png"
    monkeypatch.setattr(ai_inspector, "YOLO_MODEL_PATH", str(tmp_path / "missing-yolo26n.pt"))

    result = ai_inspector.analyze_aerial_image(sample_path, annotated_path)
    metrics = result["metrics"]

    assert metrics["engine_status"] == "MODEL WEIGHTS MISSING"
    assert metrics["detection_engine"] == "Pillow heuristic anomaly detector"
    assert metrics["inference_engine"] == "Pillow edge/color analysis"
    assert metrics["model"] == "AeroNagar CV anomaly heuristic (YOLO unavailable)"
    assert "YOLO26" not in metrics["detection_engine"]
    assert result["defect_type"] == "SURFACE_CRACK"
    assert result["detections"]
    assert annotated_path.exists()


def test_uploaded_image_validation_and_persistence(client: TestClient):
    invalid = client.post(
        "/api/v1/inspections/analyze",
        files={"file": ("capture.txt", b"not an image", "text/plain")},
    )
    assert invalid.status_code == 400

    corrupt = client.post(
        "/api/v1/inspections/analyze",
        files={"file": ("capture.png", b"not an image", "image/png")},
    )
    assert corrupt.status_code == 400

    valid = client.post(
        "/api/v1/inspections/analyze",
        files={"file": ("capture.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert valid.status_code == 400

    # A real sample exercises upload, analysis, persistence, and retrieval together.
    sample_path = Path(__file__).resolve().parent.parent.parent / "sample-data" / "sample_images" / "seed_access_road_crack.png"
    with sample_path.open("rb") as image_file:
        upload = client.post(
            "/api/v1/inspections/analyze",
            files={"file": ("road.png", image_file, "image/png")},
        )
    assert upload.status_code == 201
    result = upload.json()
    assert result["detections"]
    assert result["image_url"].startswith("/media/")

    listed = client.get("/api/v1/inspections")
    assert listed.status_code == 200
    assert any(item["inspection_code"] == result["inspection_code"] for item in listed.json())


def test_construction_comparison_and_boundary_analysis(client: TestClient):
    before = Path(__file__).resolve().parent.parent.parent / "sample-data" / "sample_images" / "seed_access_road_crack.png"
    with before.open("rb") as earlier, before.open("rb") as later:
        comparison = client.post(
            "/api/v1/construction/CON-AMR-03/compare",
            data={"before_date": "2026-11-01", "after_date": "2026-11-30"},
            files={"before_file": ("before.png", earlier, "image/png"), "after_file": ("after.png", later, "image/png")},
        )
    assert comparison.status_code == 201
    comparison_data = comparison.json()
    assert comparison_data["metrics"]["changed_pixel_ratio"] == 0
    assert "completion" not in comparison_data["metrics"]
    history = client.get("/api/v1/construction/CON-AMR-03/comparisons")
    assert history.status_code == 200
    assert history.json()[0]["comparison_code"] == comparison_data["comparison_code"]

    boundaries = client.get("/api/v1/encroachment/boundaries")
    assert boundaries.status_code == 200
    boundary = boundaries.json()[0]
    polygon = boundary["polygon"]
    screen = client.post(
        "/api/v1/encroachment/analyze",
        json={"boundary_id": boundary["boundary_id"], "asset_name": "Boundary test", "observed_polygon": polygon},
    )
    assert screen.status_code == 201
    assert screen.json()["result"]["possible_boundary_concern"] is False
    assert screen.json()["result"]["status"] == "PRELIMINARY_REVIEW"

    concern = client.post(
        "/api/v1/encroachment/analyze",
        json={
            "boundary_id": boundary["boundary_id"],
            "asset_name": "Boundary concern test",
            "observed_polygon": [[80.40, 16.40], [80.41, 16.40], [80.41, 16.41], [80.40, 16.41]],
        },
    )
    assert concern.status_code == 201
    assert concern.json()["result"]["possible_boundary_concern"] is True


def test_airspace_route_categories_and_invalid_geometry(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    outside = client.post("/api/v1/airspace/validate-route", json={"altitude_m": 75, "waypoints": [{"lat": 16.480, "lng": 80.475}, {"lat": 16.485, "lng": 80.480}]})
    assert outside.status_code == 200
    assert outside.json()["result"] == "PASS"

    restricted = client.post("/api/v1/airspace/validate-route", json={"altitude_m": 75, "waypoints": [{"lat": 16.515, "lng": 80.514}, {"lat": 16.517, "lng": 80.517}]})
    assert restricted.status_code == 200
    assert restricted.json()["result"] == "FAIL"
    assert restricted.json()["classification"] == "NO-FLY"
    assert restricted.json()["no_fly_intersections"]
    assert restricted.json()["restricted_intersections"] == []

    restricted_zone = client.post("/api/v1/airspace/validate-route", json={"altitude_m": 75, "waypoints": [{"lat": 16.510, "lng": 80.528}, {"lat": 16.510, "lng": 80.532}]})
    assert restricted_zone.status_code == 200
    assert restricted_zone.json()["result"] == "FAIL"
    assert restricted_zone.json()["classification"] == "RESTRICTED"
    assert restricted_zone.json()["restricted_intersections"]
    assert restricted_zone.json()["no_fly_intersections"] == []

    caution = client.post("/api/v1/airspace/validate-route", json={"altitude_m": 75, "waypoints": [{"lat": 16.530, "lng": 80.490}, {"lat": 16.532, "lng": 80.492}]})
    assert caution.status_code == 200
    assert caution.json()["result"] == "WARNING"
    assert caution.json()["caution_intersections"]

    from app.services import gis_engine
    monkeypatch.setattr(gis_engine, "load_geojson", lambda _: {"features": [{"properties": {"geofence_id": "BAD"}, "geometry": {"type": "Polygon", "coordinates": [[]]}}]})
    invalid = client.post("/api/v1/airspace/validate-route", json={"waypoints": [{"lat": 16.480, "lng": 80.475}, {"lat": 16.485, "lng": 80.480}]})
    assert invalid.status_code == 200
    assert invalid.json()["geometry_errors"]


def test_mission_safety_validation_persists_and_creates_alert(client: TestClient):
    drone = client.post("/api/drones", json={"drone_code": "SAFETY-01", "name": "Safety Drone", "model": "Test", "status": "IDLE", "battery_level": 12}).json()
    mission = client.post("/api/missions", json={"mission_code": "SAFETY-MSN-01", "title": "Safety validation", "mission_type": "SURVEY", "assigned_drone_id": drone["id"], "operator_name": "Operator A", "start_location": "Start", "destination": "Destination", "route": [{"lat": 16.480, "lng": 80.475}, {"lat": 16.485, "lng": 80.480}]}).json()
    validation = client.post(f"/api/v1/airspace/missions/{mission['id']}/validate", json={"minimum_battery_pct": 25})
    assert validation.status_code == 200
    assert validation.json()["result"] == "FAIL"
    assert any(check["name"] == "battery_reserve" and check["status"] == "FAIL" for check in validation.json()["checks"])
    assert client.get("/api/v1/airspace/validations").json()[0]["validation_code"] == validation.json()["validation_code"]
    assert any("SAFETY-MSN-01" in alert["title"] for alert in client.get("/api/alerts").json())


def test_delivery_lifecycle_dashboard_and_csv(client: TestClient):
    created_drone = client.post(
        "/api/drones",
        json={"drone_code": "DAY7-DRONE", "name": "Delivery Demo", "model": "Demo Carrier", "status": "IDLE", "battery_level": 96},
    )
    assert created_drone.status_code == 201
    drone_id = created_drone.json()["id"]
    mission = client.post(
        "/api/missions",
        json={
            "mission_code": "DAY7-MSN-001",
            "title": "Medicine Corridor Demo",
            "mission_type": "MEDICINE_DELIVERY",
            "priority": "HIGH",
            "operator_name": "Operator Demo",
            "start_location": "Clinic Pickup",
            "destination": "District Hospital",
            "route": [{"lat": 16.545, "lng": 80.548}, {"lat": 16.55, "lng": 80.553}],
        },
    )
    assert mission.status_code == 201
    mission_id = mission.json()["id"]
    request = client.post(
        "/api/v1/deliveries",
        json={
            "medicine_name": "Emergency Vaccine Pack",
            "package_description": "Temperature-controlled demonstration package",
            "pickup_location": "Amaravati Clinic",
            "destination_location": "District Hospital",
            "recipient_details": "Emergency department",
            "priority": "HIGH",
            "requested_delivery_time": "2026-11-30T15:00:00",
        },
    )
    assert request.status_code == 201
    delivery_id = request.json()["id"]
    assigned = client.post(f"/api/v1/deliveries/{delivery_id}/assign", json={"mission_id": mission_id, "drone_id": drone_id, "operator_name": "Operator Demo"})
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "ASSIGNED"
    started = client.post(f"/api/v1/deliveries/{delivery_id}/start", json={"minimum_battery_pct": 25})
    assert started.status_code == 200
    assert started.json()["status"] == "IN_TRANSIT"
    completed = client.post(f"/api/v1/deliveries/{delivery_id}/tick")
    assert completed.status_code == 200
    assert completed.json()["status"] == "DELIVERED"
    failed = client.post("/api/v1/deliveries", json={**request.json(), "medicine_name": "Failed Demo Pack"})
    assert failed.status_code == 201
    failed_id = failed.json()["id"]
    marked_failed = client.post(f"/api/v1/deliveries/{failed_id}/status", json={"status": "FAILED", "reason": "Controlled failure-path test."})
    assert marked_failed.status_code == 200
    assert marked_failed.json()["status"] == "FAILED"
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["deliveries"]["total"] == 2
    assert dashboard["deliveries"]["completed"] == 1
    assert dashboard["deliveries"]["failed"] == 1
    export = client.get("/api/v1/reports/export/deliveries.csv")
    assert export.status_code == 200
    assert "delivery_code" in export.text


def test_delivery_can_create_its_own_flight_mission(client: TestClient):
    drone = client.post("/api/drones", json={"drone_code": "INDEP-DRONE", "name": "Independent Delivery Drone", "model": "Test", "status": "IDLE", "battery_level": 95}).json()
    delivery = client.post("/api/v1/deliveries", json={"medicine_name": "Independent Pack", "package_description": "Demo package", "pickup_location": "Clinic", "destination_location": "Hospital", "recipient_details": "Pharmacy", "priority": "MEDIUM", "requested_delivery_time": "2026-12-01T10:00:00"}).json()
    assigned = client.post(f"/api/v1/deliveries/{delivery['id']}/assign", json={"drone_id": drone["id"], "operator_name": "Delivery Operator"})
    assert assigned.status_code == 200
    assert assigned.json()["mission_id"] is not None
    assert assigned.json()["route"]
