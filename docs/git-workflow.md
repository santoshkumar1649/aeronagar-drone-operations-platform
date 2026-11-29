# AeroNagar Git Workflow & Branching Policy

## Branches

- `main`: Always stable and deployable. Merges come exclusively from `develop`.
- `develop`: Integration branch for completed and verified features.
- `feature/backend`: FastAPI application, SQLite models, REST endpoints, and Amaravati seed data.
- `feature/ai-gis`: Aerial CV inspection engine, GeoJSON spatial calculations, and geofence compliance checks.
- `feature/frontend`: React + Vite UI, Amaravati interactive GIS map, dashboards, and visual workflows.

## Commit Conventions

Use clear, descriptive commit messages scoped to each module or milestone:
- `chore: initialize repository structure, .gitignore, and initial documentation`
- `feat(backend): add FastAPI core, SQLite models, and Amaravati seed data`
- `feat(ai-gis): add aerial defect detection engine and GeoJSON geofence validator`
- `feat(frontend): build React command dashboard and Amaravati GIS map`
- `docs: update README, setup guide, API reference, and demo screenshots`
