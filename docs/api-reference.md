# AeroNagar REST API Reference

Base URL: `http://127.0.0.1:8000/api/v1` (Interactive OpenAPI docs available at `/docs`).

## System
- `GET /health` — Service liveness probe.

## Analytics
- `GET /api/v1/analytics/overview` — Aggregated fleet, mission, inspection severity, construction progress, and safety alert KPIs.

## Drones & Fleet
- `GET /api/v1/drones` — List registered UAVs (optional `status`, `zone_id`).
- `POST /api/v1/drones` — Register a new UAV.
- `PATCH /api/v1/drones/{drone_code}` — Update UAV status, battery, zone, or coordinates.

## Missions
- `GET /api/v1/missions` — List planned, in-progress, and completed drone missions.
- `POST /api/v1/missions` — Plan a new mission (automatically enforces Amaravati `NO_FLY` geofence validation; returns `422` on breach).
- `PATCH /api/v1/missions/{mission_code}/status` — Transition mission status and synchronize assigned UAV state.

## Geospatial Intelligence (GIS)
- `GET /api/v1/gis/zones` — GeoJSON FeatureCollection of Amaravati capital city zones.
- `GET /api/v1/gis/geofences` — GeoJSON FeatureCollection of `NO_FLY`, `RESTRICTED`, and `CAUTION` zones.
- `POST /api/v1/gis/check-corridor` — Validate flight waypoints, altitude, wind speed, and battery margin.

## AI Aerial Inspections
- `GET /api/v1/inspections` — List AI aerial inspection findings and annotated media URLs.
- `GET /api/v1/inspections/samples` — List built-in Amaravati aerial sample images.
- `POST /api/v1/inspections/analyze` — Upload an aerial image (`multipart/form-data`), run CV anomaly detection, generate bounding-box overlay, and store record.
- `POST /api/v1/inspections/analyze-sample/{sample_name}` — Run AI inspection on a built-in sample capture.
- `PATCH /api/v1/inspections/{inspection_code}` — Update triage status (`OPEN`, `ACKNOWLEDGED`, `RESOLVED`).

## Construction Progress
- `GET /api/v1/construction` — List Amaravati infrastructure sites with planned vs. actual progress and variance.
- `PATCH /api/v1/construction/{site_code}` — Log drone-verified completion percentage and survey notes.

## Safety & Compliance
- `GET /api/v1/safety/alerts` — List airspace, weather, battery, and site safety alerts.
- `POST /api/v1/safety/alerts` — Log a new safety incident.
- `PATCH /api/v1/safety/alerts/{alert_code}/resolve` — Mark an alert as resolved.
