# AeroNagar — Amaravati Drone Operations & Geospatial Intelligence Platform

**AeroNagar** is an AI-powered drone operations, infrastructure monitoring, geospatial intelligence, construction progress tracking, and safety management platform purpose-built for **Amaravati, Andhra Pradesh**.

---

## Project Overview

As Amaravati undergoes large-scale smart city infrastructure expansion—spanning the Government Complex & Secretariat, Seed Access Road corridor, Krishna Riverfront flood embankments, Rayapudi smart utility hubs, Mandadam civic housing, and Nelapadu judicial precincts—AeroNagar provides engineers and UAV operators with a unified command-and-control system.

## Core Objectives

1. **Unified Drone Fleet & Mission Control** — Manage UAV inventory, battery telemetry, flight hours, autonomous corridor waypoints, and mission lifecycle synchronization.
2. **AI-Powered Infrastructure Inspection** — Analyze uploaded or sample aerial drone captures to detect thermal hotspots, surface cracks, waterlogging/erosion, and scaffolding anomalies with bounding-box overlays and confidence scoring.
3. **Geospatial Intelligence (GIS)** — Visualize Amaravati development zones, `NO_FLY` / `RESTRICTED` / `CAUTION` geofences, active drones, flight corridors, construction sites, and AI defect pins on an interactive Amaravati map.
4. **Construction Progress Tracking** — Compare scheduled vs. drone-verified actual completion across major Amaravati corridors and buildings with variance alerts and survey logs.
5. **Airspace & Site Safety Management** — Automatically block `NO_FLY` corridor violations via ray-casting point-in-polygon validation, monitor wind/battery margins, and triage active safety incidents.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 19, Vite 6, React Router, Axios, Tailwind CSS, Lucide Icons, Custom Aerospace Dark-Theme CSS |
| **Backend** | Python 3.15, FastAPI, Pydantic v2, Uvicorn, SQLAlchemy foundation models, SQLite |
| **AI & GIS Engine** | Pillow-based Aerial CV Analyzer (edge density, dark fissure, moisture & thermal hotspot localization + bounding-box annotation), GeoJSON Ray-Casting Geofence Validator & Haversine Route Estimator |
| **Testing** | Pytest, FastAPI `TestClient`, Vite production bundle check |

## Implemented Modules

- [x] **Command Overview & Amaravati GIS Map** — Executive telemetry KPIs, interactive multi-layer geospatial map (zones, geofences, flight paths, UAVs, AI defect pins, construction diamonds), severity breakdown, and live safety feed.
- [x] **Fleet & Autonomous Mission Planner** — UAV registry, corridor presets, live GIS pre-flight validation (`BLOCKED_NO_FLY` enforcement, wind & battery checks), and mission launch/completion controls.
- [x] **AI Inspection Lab** — Upload aerial imagery or run one-click analysis on built-in Amaravati captures with side-by-side raw vs. bounding-box annotated output and triage workflow (`OPEN` → `RESOLVED`).
- [x] **Construction Progress Tracker** — Planned vs. drone-verified completion bars across 6 Amaravati projects with variance tracking and aerial survey updates.
- [x] **Safety & Geofence Compliance** — Airspace geofence rules (`GF-NFZ-01`, `GF-ALT-02`, `GF-PWR-03`, `GF-RIV-04`), incident logging, and resolution workflow.

## Demonstration Screenshots

### Command Overview & Amaravati GIS Map
![Command Overview](docs/screenshots/01_command_overview.png)

### Fleet Inventory & GIS Pre-Flight Mission Planner
![Fleet and Missions](docs/screenshots/02_fleet_and_missions.png)

### AI Aerial Inspection Lab (Side-by-Side Annotated Bounding Boxes)
![AI Inspection Lab](docs/screenshots/03_ai_inspection_lab.png)

### Amaravati Infrastructure Construction Progress Tracker
![Construction Progress](docs/screenshots/04_construction_progress.png)

### Airspace Geofences & Safety Compliance Log
![Safety and Geofences](docs/screenshots/05_safety_and_geofences.png)

---

## Quick Start

### 1. Backend (FastAPI + SQLite)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- API Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`
- Run Tests: `.\.venv\Scripts\python.exe -m pytest -v`

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

- Web Dashboard: `http://127.0.0.1:5173`

### Day 1 foundation endpoints

- `GET /` — service identity
- `GET /api/health` — backend liveness
- `GET /api/dashboard` — clearly labelled `SIMULATED SAMPLE DATA` for the initial dashboard

No real drone integration or unverified AI detection result is claimed by the
Day 1 foundation.

## Documentation

- [System Architecture](docs/architecture.md)
- [REST API Reference](docs/api-reference.md)
- [Setup & Deployment Guide](docs/setup-guide.md)
- [Git Branching & Workflow](docs/git-workflow.md)
- [Project Workflow](docs/project-workflow.md)

## Repository Structure

```text
aeronagar-drone-operations-platform/
├── backend/          # FastAPI routers, SQLite database, AI & GIS services, pytest suite
├── frontend/         # React + Vite SPA, interactive Amaravati GIS map & dashboards
├── docs/             # Architecture, API reference, setup guide, demo screenshots
├── sample-data/      # Amaravati GeoJSON zones, geofences, fleet, sites & sample imagery
├── .env.example      # Environment variable template
└── .gitignore        # Ignore rules for Python, React, SQLite, uploads, .env
```

## Git Branching Workflow

- `main`: Production-ready stable branch (merges exclusively from `develop`).
- `develop`: Verified integration branch.
- `feature/backend`: FastAPI core, SQLite schema, CRUD routers, Amaravati seed dataset.
- `feature/ai-gis`: Aerial imagery defect detection & GeoJSON geofence corridor validator.
- `feature/frontend`: React + Vite UI, interactive Amaravati GIS map & inspection workflows.
