# AeroNagar System Architecture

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
3. **AI & GIS Engine (`backend/app/services/`)**:
   - Aerial imagery visual analyzer generating defect classifications, confidence scores, severity tags, and bounding-box coordinates
   - Spatial engine performing GeoJSON zone lookups, Haversine route distance & battery estimation, and ray-casting Point-in-Polygon geofence validation
4. **Sample Data (`sample-data/`)**:
   - Authentic Amaravati geospatial polygons (Government Complex, Seed Access Road, Krishna Riverfront, Rayapudi, Malkapuram, Mandadam, Secretariat)
   - Fleet, mission, construction site, and geofence fixtures plus synthetic aerial test imagery
