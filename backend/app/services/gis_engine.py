"""Geospatial intelligence engine for Amaravati zones, corridors, and geofence validation."""

import json
import math
from functools import lru_cache

from ..config import SAMPLE_DATA_DIR


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 points."""
    earth_radius_km = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * earth_radius_km * math.asin(math.sqrt(a))


def point_in_polygon(lat: float, lng: float, ring: list[list[float]]) -> bool:
    """Ray-casting point-in-polygon test against a GeoJSON [lng, lat] ring."""
    inside = False
    n = len(ring)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        intersects = ((yi > lat) != (yj > lat)) and (
            lng < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


@lru_cache(maxsize=4)
def load_geojson(filename: str) -> dict:
    """Load and cache GeoJSON feature collections from sample-data."""
    path = SAMPLE_DATA_DIR / filename
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    return json.loads(path.read_text(encoding="utf-8"))


def find_zone_for_point(lat: float, lng: float) -> dict | None:
    """Return Amaravati zone properties containing the given coordinate, if any."""
    zones = load_geojson("amaravati_zones.geojson")
    for feature in zones.get("features", []):
        coords = feature.get("geometry", {}).get("coordinates", [])
        if coords and point_in_polygon(lat, lng, coords[0]):
            return feature.get("properties")
    return None


def compute_route_metrics(
    waypoints: list[dict], speed_mps: float = 9.0
) -> tuple[float, float, float]:
    """Return total distance (km), duration (min), and estimated battery draw (%)."""
    total_km = 0.0
    for idx in range(len(waypoints) - 1):
        total_km += haversine_km(
            waypoints[idx]["lat"],
            waypoints[idx]["lng"],
            waypoints[idx + 1]["lat"],
            waypoints[idx + 1]["lng"],
        )
    duration_min = (total_km * 1000.0) / max(speed_mps, 1.0) / 60.0
    est_battery_draw = min(95.0, round(duration_min * 2.4 + 6.0, 1))
    return round(total_km, 2), round(max(duration_min, 1.0), 1), est_battery_draw


def _sample_corridor_points(waypoints: list[dict], samples_per_leg: int = 8) -> list[dict]:
    """Interpolate dense points along flight legs so geofence crossings are not missed."""
    if len(waypoints) == 1:
        return waypoints
    sampled: list[dict] = []
    for idx in range(len(waypoints) - 1):
        p1, p2 = waypoints[idx], waypoints[idx + 1]
        for step in range(samples_per_leg + 1):
            t = step / samples_per_leg
            sampled.append(
                {
                    "lat": p1["lat"] + (p2["lat"] - p1["lat"]) * t,
                    "lng": p1["lng"] + (p2["lng"] - p1["lng"]) * t,
                }
            )
    return sampled


def validate_corridor(
    waypoints: list[dict],
    altitude_m: float,
    wind_mps: float = 6.5,
    battery_pct: int = 85,
) -> dict:
    """Evaluate airspace geofence compliance, weather ceiling, and battery margin."""
    geofences = load_geojson("safety_geofences.geojson").get("features", [])
    sampled = _sample_corridor_points(waypoints)

    violations: list[dict] = []
    warnings: list[dict] = []
    seen_ids: set[str] = set()

    for pt in sampled:
        for feat in geofences:
            props = feat.get("properties", {})
            gf_id = props.get("geofence_id", "")
            coords = feat.get("geometry", {}).get("coordinates", [])
            if not coords or not point_in_polygon(pt["lat"], pt["lng"], coords[0]):
                continue
            if gf_id in seen_ids:
                continue
            seen_ids.add(gf_id)
            level = props.get("restriction_level", "CAUTION")
            max_alt = props.get("max_altitude_m", 120)
            entry = {
                "geofence_id": gf_id,
                "name": props.get("name"),
                "restriction_level": level,
                "max_altitude_m": max_alt,
                "reason": props.get("reason"),
            }
            if level == "NO_FLY" or altitude_m > max_alt:
                violations.append(entry)
            else:
                warnings.append(entry)

    dist_km, est_min, est_battery = compute_route_metrics(waypoints)

    if wind_mps >= 12.0:
        violations.append(
            {
                "geofence_id": "WX-WIND-LIMIT",
                "name": "High Surface Wind Threshold",
                "restriction_level": "WEATHER_HOLD",
                "max_altitude_m": 0,
                "reason": f"Surface wind {wind_mps} m/s exceeds 12.0 m/s safe UAV ceiling.",
            }
        )
    elif wind_mps >= 9.5:
        warnings.append(
            {
                "geofence_id": "WX-WIND-ADVISORY",
                "name": "Moderate Crosswind Advisory",
                "restriction_level": "CAUTION",
                "max_altitude_m": 120,
                "reason": f"Wind {wind_mps} m/s requires stabilized gimbal compensation.",
            }
        )

    if battery_pct < est_battery + 15:
        warnings.append(
            {
                "geofence_id": "BAT-MARGIN-LOW",
                "name": "Reserve Battery Margin Alert",
                "restriction_level": "CAUTION",
                "max_altitude_m": 120,
                "reason": f"Battery {battery_pct}% is close to estimated draw {est_battery}% + 15% RTH buffer.",
            }
        )

    if any(v["restriction_level"] == "NO_FLY" for v in violations):
        clearance = "BLOCKED_NO_FLY"
    elif violations:
        clearance = "RESTRICTED_HOLD"
    elif warnings:
        clearance = "CAUTION"
    else:
        clearance = "CLEARED"

    covered_zones = []
    seen_zones = set()
    for pt in sampled[::4]:
        zone = find_zone_for_point(pt["lat"], pt["lng"])
        if zone and zone["zone_id"] not in seen_zones:
            seen_zones.add(zone["zone_id"])
            covered_zones.append({"zone_id": zone["zone_id"], "name": zone["name"]})

    return {
        "clearance": clearance,
        "approved": len(violations) == 0,
        "distance_km": dist_km,
        "estimated_duration_min": est_min,
        "estimated_battery_draw_pct": est_battery,
        "covered_zones": covered_zones,
        "violations": violations,
        "warnings": warnings,
    }


def validate_airspace_route(waypoints: list[dict], altitude_m: float = 75.0) -> dict:
    """Validate a route against demo airspace polygons without claiming regulatory approval."""
    try:
        geojson = load_geojson("safety_geofences.geojson")
        geofences = geojson.get("features", [])
        if not isinstance(geofences, list):
            raise TypeError("GeoJSON features must be a list.")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        reason = f"Demo airspace GeoJSON could not be loaded: {exc}"
        return {
            "result": "FAIL",
            "restricted_intersections": [],
            "caution_intersections": [],
            "geometry_errors": [{"geofence_id": "GEOJSON-ERROR", "reason": reason}],
            "reasons": [reason],
            "demo_data": True,
            "disclaimer": "Demonstration GeoJSON only; this is not official DGCA/DigitalSky airspace authorization.",
        }
    restricted: list[dict] = []
    no_fly: list[dict] = []
    caution: list[dict] = []
    geometry_errors: list[dict] = []
    sampled = _sample_corridor_points(waypoints) if len(waypoints) >= 2 else waypoints
    seen: set[str] = set()
    for feature in geofences:
        if not isinstance(feature, dict):
            geometry_errors.append({"geofence_id": "UNKNOWN", "reason": "GeoJSON feature is invalid."})
            continue
        properties = feature.get("properties", {})
        geometry = feature.get("geometry", {})
        if not isinstance(properties, dict):
            properties = {}
        if not isinstance(geometry, dict):
            geometry = {}
        ring = geometry.get("coordinates", [[]])[0] if geometry.get("type") == "Polygon" else []
        fence_id = properties.get("geofence_id", "UNKNOWN")
        if len(ring) < 4:
            geometry_errors.append({"geofence_id": fence_id, "reason": "Polygon geometry is missing or invalid."})
            continue
        try:
            intersects = any(point_in_polygon(point["lat"], point["lng"], ring) for point in sampled)
        except (TypeError, IndexError, ZeroDivisionError):
            geometry_errors.append({"geofence_id": fence_id, "reason": "Polygon coordinates could not be evaluated."})
            continue
        if not intersects or fence_id in seen:
            continue
        seen.add(fence_id)
        item = {
            "geofence_id": fence_id,
            "name": properties.get("name", "Unnamed demo zone"),
            "category": properties.get("restriction_level", "UNKNOWN"),
            "description": properties.get("reason", "No description available."),
            "max_altitude_m": properties.get("max_altitude_m"),
        }
        if properties.get("restriction_level") == "NO_FLY":
            no_fly.append(item)
        elif properties.get("restriction_level") == "RESTRICTED" or (properties.get("max_altitude_m") is not None and altitude_m > properties["max_altitude_m"]):
            restricted.append(item)
        else:
            caution.append(item)
    result = "FAIL" if no_fly or restricted or geometry_errors else "WARNING" if caution else "PASS"
    classification = "NO-FLY" if no_fly else "RESTRICTED" if restricted or geometry_errors else "CAUTION" if caution else "PASS"
    return {
        "result": result,
        "classification": classification,
        "no_fly_intersections": no_fly,
        "restricted_intersections": restricted,
        "caution_intersections": caution,
        "geometry_errors": geometry_errors,
        "reasons": [item["description"] for item in restricted + caution] + [item["reason"] for item in geometry_errors],
        "demo_data": True,
        "disclaimer": "Demonstration GeoJSON only; this is not official DGCA/DigitalSky airspace authorization.",
    }
