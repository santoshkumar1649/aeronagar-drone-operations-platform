# AeroNagar — Amaravati Drone Operations & Geospatial Intelligence Platform

**AeroNagar** is an AI-powered drone operations, infrastructure monitoring, geospatial intelligence, construction progress tracking, and safety management platform purpose-built for the capital city development of **Amaravati, Andhra Pradesh**.

---

## Project Overview

As Amaravati undergoes large-scale smart city infrastructure expansion—spanning Government Complex precincts, Seed Access corridors, Krishna Riverfront floodplains, bridges, and urban utility networks—city engineers and drone operators require a unified command-and-control platform. AeroNagar brings together fleet telemetry, autonomous mission planning, AI-assisted aerial defect detection, GIS geofence compliance, construction milestone tracking, and incident alerting into a single operational workspace.

## Core Objectives

1. **Unified Drone Fleet & Mission Control** — Manage UAV inventory, battery health, flight readiness, waypoints, and live mission execution across Amaravati zones.
2. **AI-Powered Infrastructure Inspection** — Analyze uploaded aerial imagery to detect structural cracks, corrosion, surface spalling, thermal anomalies, waterlogging, and safety hazards with severity scoring.
3. **Geospatial Intelligence (GIS)** — Visualize Amaravati administrative sectors, no-fly/restricted airspace geofences, flight corridors, inspection pins, and construction zones on an interactive GeoJSON map.
4. **Construction Progress Tracking** — Compare scheduled vs. actual completion across major Amaravati corridors and public buildings with aerial survey logs and KPIs.
5. **Airspace & Site Safety Management** — Enforce geofence breach checks, weather/wind thresholds, battery fail-safe rules, and incident response workflows.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18+, Vite, Tailwind CSS / Custom Design System, Leaflet / React-Leaflet (GIS Map), Recharts / SVG Analytics, Lucide Icons |
| **Backend** | Python, FastAPI, Pydantic, Uvicorn, SQLite (SQLAlchemy / sqlite3) |
| **AI & GIS Engine** | Aerial Imagery CV Analyzer (Pillow / OpenCV / NumPy + deterministic/heuristic & visual feature extraction), GeoJSON Spatial Analysis (Haversine, Point-in-Polygon geofence checks, corridor coverage) |
| **Testing & Tooling** | Pytest, FastAPI TestClient, Vite Build, Git Feature-Branch Workflow |

## Planned & Implemented Modules

- [ ] **Fleet & Telemetry Operations** — Drone registry, status tracking, battery/flight-hour diagnostics, and zone assignment.
- [ ] **Mission Planner & Flight Control** — Waypoint routing, corridor survey scheduling, airspace pre-flight safety validation, and mission lifecycle management.
- [ ] **AI Aerial Inspection Lab** — Upload aerial/drone imagery, run automated defect & hazard detection, generate annotated bounding-box overlays, and triage maintenance actions.
- [ ] **Amaravati Geospatial Command Map** — Interactive multi-layer GIS map displaying Amaravati zones, restricted airspace geofences, active drones, flight paths, and inspection markers.
- [ ] **Construction Progress Tracker** — Zone-by-zone milestone tracking, planned vs. actual progress analytics, and aerial survey evidence logs.
- [ ] **Safety & Compliance Center** — Real-time geofence compliance checker, wind/battery risk alerts, and incident reporting & resolution.

## Repository Structure

```text
aeronagar-drone-operations-platform/
├── backend/          # FastAPI API, SQLite database, AI/GIS services, tests
├── frontend/         # React + Vite command dashboard & GIS map UI
├── docs/             # Architecture, API reference, setup guide, screenshots
├── sample-data/      # Amaravati GeoJSON zones, geofences, fleet & sample images
├── .env.example      # Environment variable template
└── .gitignore        # Ignore rules for Python, React, SQLite, uploads, .env
```

## Git Branching Workflow

- `main`: Production-ready, stable releases only.
- `develop`: Integration branch where completed feature branches are merged and tested.
- `feature/backend`: FastAPI core API, SQLite schema, CRUD endpoints, and seed data.
- `feature/ai-gis`: Aerial imagery analysis, GeoJSON spatial engine, and geofence validation.
- `feature/frontend`: React + Vite UI, interactive Amaravati GIS map, charts, and inspection lab.

---

*Status: Initial repository scaffolding initialized. Feature development proceeding across dedicated branches.*
