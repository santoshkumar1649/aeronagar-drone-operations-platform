% AeroNagar
% Amaravati drone operations, geospatial intelligence and infrastructure monitoring
% Final presentation | Demonstration platform

---

# 1. AeroNagar

## A unified command centre for simulated drone operations and infrastructure evidence

Amaravati-focused demonstration platform

**Important:** demo zones, telemetry, movement and delivery are simulated. Current image analysis uses a Pillow heuristic fallback.

---

# 2. The operational problem

- Fleet, missions, inspections and safety evidence are often split across tools.
- Infrastructure teams need a common map and a common record of decisions.
- Image change, boundary concerns and route checks need context and history.
- A useful demonstration must show what is measured, what is simulated and what still requires human review.

---

# 3. Proposed solution

## One workflow from mission planning to reporting

1. Manage demo drones, operators and missions.
2. Capture inspection evidence and annotated image output.
3. Compare construction images without confusing change with completion.
4. Review preliminary boundary concerns and demonstration airspace zones.
5. Safety-gate simulated medicine delivery.
6. Export persisted operational records.

---

# 4. System architecture

```mermaid
flowchart LR
  UI[React/Vite SPA] --> API[FastAPI /api and /api/v1]
  API --> DB[(SQLite records)]
  API --> MEDIA[(uploads and annotations)]
  API --> IMG[Pillow heuristic image analysis]
  API --> GEO[GeoJSON + ray-casting fallback]
```

The frontend and backend run independently in development. OpenAPI is available at `/docs`.

---

# 5. Operations dashboard and fleet

![Actual dashboard capture](screenshots/01_command_overview.png)

- Persisted operational counts for drones, missions, alerts and deliveries.
- Shared navigation across nine workflow pages.
- Fleet status and battery are inputs to mission and delivery validation.

---

# 6. Mission management and GPS simulation

![Actual fleet and missions capture](screenshots/02_fleet_and_missions.png)

- Create, assign, start and simulate missions.
- Display route and lifecycle state.
- Keep simulated GPS movement separate from live telemetry claims.

---

# 7. Image inspection and construction monitoring

![Actual AI inspection capture](screenshots/03_ai_inspection_lab.png)

- Upload or select a sample image.
- Persist analysis, annotation media, classes, confidence and boxes.
- Current verified runtime: Pillow heuristic fallback; no YOLO model enabled.
- Construction comparison returns visual difference metrics, not a progress percentage.

---

# 8. GIS boundary and airspace safety

![Actual safety/geofence capture](screenshots/05_safety_and_geofences.png)

- Sample GeoJSON boundaries and demonstration permitted/caution/restricted zones.
- Route intersection checks with clear reasons.
- Preliminary overlap concerns require human verification.
- A failed safety validation cannot be presented as safe for flight.

---

# 9. Medicine delivery simulation

## Safety-gated, controlled and explicitly simulated

- Create a request with package, pickup, destination, recipient and priority.
- Assign an existing available drone and mission.
- Validate battery, operator, route and restricted-zone conditions.
- Advance scheduled → assigned → ready → in transit → delivered.
- Failure/cancellation remains visible in history.

No physical medicine transport occurs.

---

# 10. Reports, testing and verification

- Reports summary is built from persisted records.
- CSV exports cover deliveries, missions, inspections, comparisons and validations.
- Backend regression suite: **15 passed**.
- Python compilation: **passed**.
- Frontend production build: **passed**.
- All nine frontend routes loaded successfully in browser verification.

---

# 11. Limitations and future scope

- No physical drone, live telemetry or flight-authorisation integration.
- YOLO/Ultralytics, OpenCV and Shapely are not active in the verified environment.
- Heuristic image labels are not damage certification or proof of an offence.
- Image difference is not construction completion.
- Demo zones are not official DGCA/DigitalSky restrictions.
- Future scope: validated models, live feeds, authenticated roles, approved geospatial sources and human-in-the-loop review workflows.

---

# 12. Conclusion

## AeroNagar makes the operational story visible

The platform connects fleet, mission, image, GIS, safety, delivery and reporting workflows in one demonstrable interface.

It is ready for final presentation as a transparent software demonstration, with the boundary between persisted evidence, heuristics and simulation clearly stated.

**Reference:** [README](../README.md) · [API reference](api-reference.md) · [Demo script](demo-script.md)
