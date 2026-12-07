"""Preliminary polygon overlap checks for human-reviewed boundary analysis."""

from typing import Iterable


Point = list[float]  # GeoJSON order: [longitude, latitude]


def _orientation(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    values = (_orientation(a, b, c), _orientation(a, b, d), _orientation(c, d, a), _orientation(c, d, b))
    return (values[0] == 0 or values[1] == 0 or (values[0] > 0) != (values[1] > 0)) and (values[2] == 0 or values[3] == 0 or (values[2] > 0) != (values[3] > 0))


def point_in_polygon(point: Point, polygon: list[Point]) -> bool:
    inside = False
    x, y = point
    for index, current in enumerate(polygon):
        previous = polygon[index - 1]
        if ((current[1] > y) != (previous[1] > y)) and x < (previous[0] - current[0]) * (y - current[1]) / ((previous[1] - current[1]) or 1e-12) + current[0]:
            inside = not inside
    return inside


def analyze_boundary(authorized: list[Point], observed: list[Point]) -> dict:
    """Detect geometric concerns only; this is not a legal encroachment finding."""
    auth = authorized[:-1] if authorized and authorized[0] == authorized[-1] else authorized
    obs = observed[:-1] if observed and observed[0] == observed[-1] else observed
    if auth == obs:
        return {
            "possible_boundary_concern": False,
            "outside_observed_vertex_count": 0,
            "boundary_edge_crossing": False,
            "status": "PRELIMINARY_REVIEW",
            "disclaimer": "Geometric screening only; requires human survey and legal verification. It does not establish encroachment.",
        }
    outside_vertices = [point for point in obs if not point_in_polygon(point, auth)]
    edge_crossing = any(
        _segments_intersect(auth[i], auth[(i + 1) % len(auth)], obs[j], obs[(j + 1) % len(obs)])
        for i in range(len(auth)) for j in range(len(obs))
    )
    possible_concern = bool(outside_vertices or edge_crossing)
    return {
        "possible_boundary_concern": possible_concern,
        "outside_observed_vertex_count": len(outside_vertices),
        "boundary_edge_crossing": edge_crossing,
        "status": "PRELIMINARY_REVIEW",
        "disclaimer": "Geometric screening only; requires human survey and legal verification. It does not establish encroachment.",
    }
