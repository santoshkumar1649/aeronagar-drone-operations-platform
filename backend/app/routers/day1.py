"""Stable Day 1 system and dashboard endpoints."""

from fastapi import APIRouter

router = APIRouter(tags=["Day 1 foundation"])


@router.get("/")
def root() -> dict:
    return {"name": "AeroNagar", "service": "drone-operations-platform", "status": "ready"}


@router.get("/api/health")
def api_health() -> dict:
    return {"status": "healthy", "service": "aeronagar-backend", "city": "Amaravati"}


@router.get("/api/dashboard")
def dashboard() -> dict:
    return {
        "data_status": "SIMULATED SAMPLE DATA",
        "note": "For Day 1 UI development only; no live drone integration is claimed.",
        "fleet": {"total_drones": 6, "active_drones": 4, "ready_drones": 2},
        "missions": {"scheduled": 8, "in_progress": 3, "completed": 21},
        "alerts": {"open": 4, "critical": 1},
        "coverage": {"surveyed_sq_km": 42.8, "target_sq_km": 60.0},
    }
