# AeroNagar system architecture

## Runtime architecture

```mermaid
flowchart LR
    Browser[React/Vite SPA\nDashboard and workflow pages]
    Ops[/api operational routes/]
    Feature[/api/v1 feature routes/]
    FastAPI[FastAPI application\nstartup seed and media serving]
    SQLA[(SQLite / SQLAlchemy\nUser Drone Mission Alert)]
    Helper[(SQLite helper schema\ninspection construction boundary\nvalidation delivery records)]
    Media[(uploads and generated media)]
    Browser --> Ops
    Browser --> Feature
    Ops --> FastAPI
    Feature --> FastAPI
    FastAPI --> SQLA
    FastAPI --> Helper
    FastAPI --> Media
```

The frontend entry point is [App.jsx](../frontend/src/App.jsx). API clients are in [client.js](../frontend/src/api/client.js). The backend application and router registration are in [main.py](../backend/app/main.py). The operational SQLAlchemy models are in [models.py](../backend/app/models.py); later feature tables and sessions are defined in [database.py](../backend/app/database.py).

## Data and capability boundaries

- **Actual persisted records:** drones, missions, alerts, inspections, construction sites/comparisons, boundary analyses, flight validations and deliveries.
- **Simulated:** GPS mission movement, delivery movement and telemetry, seeded operational data, and demonstration airspace zones.
- **Heuristic fallback:** Pillow image analysis and the ray-casting geospatial fallback in the current environment.
- **Optional integrations not active in the verified environment:** YOLO/Ultralytics, OpenCV and Shapely.

The API exposes Swagger/OpenAPI at `/docs` and generated schema at `/openapi.json`. Uploaded and annotated media are served at `/media`.

## Frontend/backend/database interaction

The SPA loads shared dashboard, fleet, mission, inspection, boundary, construction and delivery data during bootstrap. Feature pages then call their route-specific APIs, while mutations refresh local state or reload the relevant collection. A safety validation is persisted before a delivery simulation is allowed to depart.

See [workflows.md](workflows.md) for the complete mission, inspection, construction, airspace and delivery diagrams.

## Presentation assets

The final slide deck uses the existing application captures in [docs/screenshots](screenshots) and makes no claim that a screenshot represents live operational data. The five-to-seven-minute sequence is in [demo-script.md](demo-script.md).
