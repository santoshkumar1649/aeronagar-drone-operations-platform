"""Idempotent sample data for the Day 2 SQLAlchemy API."""

from datetime import datetime, timedelta

from sqlalchemy import select

from .models import Day2Alert, Day2Drone, Day2Mission, SessionLocal


def seed_day2_data() -> None:
    with SessionLocal() as session:
        if session.scalar(select(Day2Drone.id).limit(1)) is not None:
            return
        drones = [
            Day2Drone(drone_code="AN-D2-01", name="Garuda One", model="Matrice 350 RTK", status="ACTIVE", battery_level=86, latitude=16.5131, longitude=80.5165),
            Day2Drone(drone_code="AN-D2-02", name="Garuda Two", model="Mavic 3 Enterprise", status="IDLE", battery_level=94, latitude=16.5212, longitude=80.5221),
            Day2Drone(drone_code="AN-D2-03", name="Krishna Scout", model="Matrice 30T", status="MAINTENANCE", battery_level=42, latitude=16.545, longitude=80.518),
            Day2Drone(drone_code="AN-D2-04", name="Capital Mapper", model="Autel EVO Max 4T", status="ACTIVE", battery_level=71, latitude=16.5068, longitude=80.4894),
        ]
        session.add_all(drones)
        session.flush()
        session.add_all([
            Day2Mission(mission_code="D2-MSN-001", title="Seed Access Road Survey", mission_type="INFRASTRUCTURE", status="ACTIVE", assigned_drone_id=drones[0].id, start_location="Government Complex", destination="Seed Access Road"),
            Day2Mission(mission_code="D2-MSN-002", title="Riverfront Embankment Scan", mission_type="INSPECTION", status="COMPLETED", assigned_drone_id=drones[3].id, start_location="Krishna Riverfront", destination="Rayapudi"),
            Day2Mission(mission_code="D2-MSN-003", title="Malkapuram Grid Mapping", mission_type="MAPPING", status="PENDING", assigned_drone_id=drones[1].id, start_location="Malkapuram", destination="Mandadam"),
        ])
        now = datetime.utcnow()
        session.add_all([
            Day2Alert(title="Battery reserve review", description="AN-D2-03 requires maintenance before next dispatch.", severity="HIGH", status="PENDING", created_at=now - timedelta(minutes=18)),
            Day2Alert(title="Wind advisory", description="Review operating conditions along the Krishna Riverfront corridor.", severity="MEDIUM", status="PENDING", created_at=now - timedelta(hours=2)),
            Day2Alert(title="Mission completed", description="Riverfront Embankment Scan completed successfully.", severity="LOW", status="RESOLVED", created_at=now - timedelta(hours=5)),
        ])
        session.commit()
