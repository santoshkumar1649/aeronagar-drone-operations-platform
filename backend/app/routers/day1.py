"""Stable Day 1 system and dashboard endpoints."""

from fastapi import APIRouter

router = APIRouter(tags=["Day 1 foundation"])


@router.get("/")
def root() -> dict:
    return {"name": "AeroNagar", "service": "drone-operations-platform", "status": "ready"}


@router.get("/api/health")
def api_health() -> dict:
    return {"status": "healthy", "service": "aeronagar-backend", "city": "Amaravati"}


