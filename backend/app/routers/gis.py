"""Geospatial intelligence endpoints for Amaravati zones, geofences, and corridor validation."""

from fastapi import APIRouter

from ..schemas import GeofenceCheckRequest
from ..services.gis_engine import load_geojson, validate_corridor


router = APIRouter(prefix="/gis", tags=["GIS & Airspace"])


@router.get("/zones")
def get_amaravati_zones() -> dict:
    """Return GeoJSON FeatureCollection of Amaravati capital city operational zones."""
    return load_geojson("amaravati_zones.geojson")


@router.get("/geofences")
def get_safety_geofences() -> dict:
    """Return GeoJSON FeatureCollection of Amaravati no-fly, restricted, and caution geofences."""
    return load_geojson("safety_geofences.geojson")


@router.post("/check-corridor")
def check_flight_corridor(payload: GeofenceCheckRequest) -> dict:
    """Validate mission waypoints against geofences, altitude limits, wind, and battery margin."""
    waypoints = [wp.model_dump() for wp in payload.waypoints]
    return validate_corridor(
        waypoints=waypoints,
        altitude_m=payload.altitude_m,
        wind_mps=payload.wind_mps,
        battery_pct=payload.battery_pct,
    )
