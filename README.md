# AeroNagar

## Amaravati drone operations, geospatial intelligence and infrastructure monitoring

AeroNagar is a demonstration platform for coordinating simulated drone missions, inspecting uploaded aerial imagery, reviewing construction image comparisons, validating routes against demonstration airspace zones, and simulating medicine deliveries.

It is not a live flight-control system, an approved aviation-authorisation system, a legal encroachment service, or a structural-certification tool.

## Problem and objectives

Infrastructure teams need a shared view of fleet state, missions, inspection evidence, boundaries, airspace checks and delivery activity. AeroNagar provides that workflow with a React command centre, FastAPI APIs, SQLite persistence and clearly labelled simulated or heuristic data where live integrations are unavailable.

Objectives:

- manage demo drones, operators, missions and alerts;
- retain inspection, comparison, boundary and flight-validation records;
- show the evidence and reasons behind safety decisions;
- keep actual image-analysis output separate from simulated telemetry; and
- provide reproducible reports and CSV exports from persisted records.

## Features and modules

- Operations dashboard with fleet, mission, alert and delivery statistics.
- Drone fleet management and mission lifecycle with GPS route simulation.
- AI Image Analysis using the current Pillow heuristic fallback; no YOLO model is enabled in the current environment.
- Construction Monitoring with two-image comparison, OpenCV when installed, and a clearly labelled Pillow fallback.
- Preliminary GeoJSON boundary/encroachment screening requiring human verification.
- Demonstration airspace zones and route/safety validation with PASS, WARNING or FAIL outcomes.
- Medicine delivery request, assignment, safety-gated simulation and history.
- Reports summary and CSV exports for persisted deliveries, missions, inspections, comparisons and validations.

## Technology stack

| Layer | Actual repository technology |
| --- | --- |
| Frontend | React 19, Vite 6, React Router, Axios, Recharts, Lucide React, CSS/Tailwind-compatible styling |
| Backend | Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, SQLite |
| Image analysis | Pillow heuristic analyzer; OpenCV and YOLO/Ultralytics are optional and not active in the current environment |
| Geospatial analysis | GeoJSON plus an in-repository ray-casting fallback; Shapely is optional and not active in the current environment |
| Testing | Pytest, FastAPI TestClient, Vite production build, Python compilation and `git diff --check` |

## Actual architecture

The frontend is a Vite single-page application. It calls the newer operational routes under `/api` and the feature routes under `/api/v1`. FastAPI creates/initialises the SQLite schema at startup, serves uploaded and generated media under `/media`, and exposes OpenAPI documentation at `/docs`. The project currently has a dual persistence path: SQLAlchemy tables for the Day 2 operational entities and a small SQLite helper schema for the later inspection, construction, boundary, validation and delivery records. See [architecture.md](docs/architecture.md) and [workflows.md](docs/workflows.md).

## Repository structure

```text
aeronagar-drone-operations-platform/
├── backend/
│   ├── app/main.py              # FastAPI app and startup initialisation
│   ├── app/routers/             # API route modules
│   ├── app/services/            # Image, GIS and comparison services
│   ├── app/models.py            # SQLAlchemy operational models
│   ├── app/database.py          # SQLite schema/session helpers
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   ├── src/App.jsx              # routes and bootstrap data loading
│   ├── src/api/client.js        # API clients
│   ├── src/pages/               # dashboard and feature pages
│   └── src/components/          # shell, maps and workflow components
├── docs/
│   ├── architecture.md
│   ├── workflows.md
│   ├── api-reference.md
│   ├── demo-script.md
│   └── screenshots/
├── sample-data/                 # demo GeoJSON and image fixtures
├── .env.example                 # backend and frontend reference variables
└── README.md
```

## Installation and local setup

Requirements: Python 3.10+ (the verified environment is Python 3.15), Node.js/npm, and a Windows PowerShell or equivalent shell. Backend requirements are listed in [requirements.txt](backend/requirements.txt); frontend dependencies are declared in [package.json](frontend/package.json).

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The backend defaults to SQLite and creates its local database/media directories on startup. Use `http://127.0.0.1:8000/docs` for interactive OpenAPI documentation and `http://127.0.0.1:8000/api/health` for liveness.

### Frontend

In a second shell:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. Vite proxies `/api`, `/media` and `/health` to the backend during development.

## Environment configuration

The root [.env.example](.env.example) documents backend variables such as `DATABASE_URL`, `UPLOAD_DIR`, CORS origins and the frontend API base URL. The frontend template is [frontend/.env.example](frontend/.env.example). The backend reads variables from the process environment; it does not load `.env` files automatically, so set backend variables in the shell, IDE or process manager when overriding defaults. Vite loads `frontend/.env` automatically.

No demo credentials are required or included. This project has no authentication flow.

## Testing and quality checks

From `backend` with the virtual environment active:

```powershell
python -m pytest -q
python -m compileall app tests
```

From `frontend`:

```powershell
npm run build
```

From the repository root:

```powershell
git diff --check
```

The complete endpoint inventory and request/response examples are in [api-reference.md](docs/api-reference.md). The five-to-seven-minute walkthrough is in [demo-script.md](docs/demo-script.md). The final presentation source is [AeroNagar_Final_Presentation.md](docs/AeroNagar_Final_Presentation.md).

## Limitations and responsible interpretation

- No physical drone, live telemetry, live GPS feed or medicine transport is connected.
- Delivery movement and telemetry are simulated.
- Current image analysis is a Pillow heuristic fallback, not YOLO/Ultralytics inference. Its labels are visual heuristics, not proof of damage, construction progress or an offence.
- Pixel/image difference is an image-change metric, not a construction-completion percentage.
- Demo zones and sample GeoJSON are not official DGCA, DigitalSky or other regulatory restrictions.
- Boundary results are preliminary overlap concerns and require human/GIS/legal verification; they do not establish illegal encroachment.
- The safety validator is a software demonstration and a PASS does not guarantee a real flight is safe or authorised.
- The current test environment does not have OpenCV, Shapely, NumPy, YOLO or Ultralytics enabled.

## Documentation

- [Architecture](docs/architecture.md)
- [Workflow diagrams](docs/workflows.md)
- [API reference](docs/api-reference.md)
- [Demo script](docs/demo-script.md)
- [Setup guide](docs/setup-guide.md)
- [Git workflow](docs/git-workflow.md)
- [Project workflow](docs/project-workflow.md)
