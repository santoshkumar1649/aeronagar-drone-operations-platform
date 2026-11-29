# AeroNagar System Architecture

## Day 1 foundation

The platform is independently runnable as a Vite frontend and FastAPI backend.
The frontend provides a responsive government-tech command shell with reusable
dashboard components, sidebar navigation, top navigation, React Router URL state,
Axios API access, and Tailwind CSS configuration. The backend exposes stable
foundation endpoints at `/`, `/api/health`, and `/api/dashboard` in addition to
the existing feature API under `/api/v1`.

`/api/dashboard` intentionally returns clearly labelled simulated sample data.
It is not telemetry and does not represent a live drone integration.

## High-Level Components

1. **Frontend (`frontend/`)**: React + Vite SPA providing:
   - Command Center overview KPIs & live fleet health
   - Interactive Amaravati GIS Map (zones, geofences, drones, flight corridors, inspection pins)
   - Mission Planner with automated airspace pre-flight checks
   - AI Inspection Lab for aerial image upload & annotated defect review
   - Construction Progress Tracker (planned vs. actual timelines)
   - Safety & Compliance Console
2. **Backend (`backend/`)**: FastAPI REST API + SQLite persistence:
   - Modular routers for `/drones`, `/missions`, `/inspections`, `/construction`, `/safety`, `/gis`, `/analytics`
   - Automatic schema creation and Amaravati seed dataset bootstrap on startup
   - SQLAlchemy foundation models for User, Drone, Mission, and Alert
3. **AI & GIS Engine (`backend/app/services/`)**:
   - Aerial imagery visual analyzer generating defect classifications, confidence scores, severity tags, and bounding-box coordinates
   - Spatial engine performing GeoJSON zone lookups, Haversine route distance & battery estimation, and ray-casting Point-in-Polygon geofence validation
4. **Sample Data (`sample-data/`)**:
   - Authentic Amaravati geospatial polygons (Government Complex, Seed Access Road, Krishna Riverfront, Rayapudi, Malkapuram, Mandadam, Secretariat)
   - Fleet, mission, construction site, and geofence fixtures plus synthetic aerial test imagery
