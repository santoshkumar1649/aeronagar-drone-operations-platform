# AeroNagar five-to-seven-minute demonstration script

Use the running backend at `http://127.0.0.1:8000` and frontend at `http://127.0.0.1:5173`. Keep the browser on the shared dashboard tab and open each page from the left navigation. This is a controlled software demonstration: drone movement, telemetry, delivery and zone data are simulated.

## 0:00–0:35 — Dashboard

Open **Dashboard**. Point out fleet, mission, alert and delivery cards, recent activity and the Amaravati command map. Say that the dashboard is backed by application records, while telemetry and seeded demo content are simulated.

Expected: the page loads without an authentication step and shows current persisted counts.

Fallback: refresh once, confirm the backend is running on port 8000, then use `/api/health`.

## 0:35–1:00 — Drone fleet

Open **Drone Fleet**. Show status, battery and availability. Explain that these are simulated fleet records used by missions and delivery assignment.

Expected: existing demo drones are listed and can be selected for workflows.

Fallback: use the existing seeded drone; do not create duplicate records during the presentation.

## 1:00–1:45 — Mission lifecycle

Open **Missions**, create or select a mission, assign an available drone and operator, then run the simulation. Show the status progression and route map.

Expected: the mission moves through the implemented simulated lifecycle and the dashboard refreshes.

Fallback: select an existing planned mission and use its simulate control.

## 1:45–2:25 — AI image inspection

Open **AI Image Analysis** and upload a valid image or choose a built-in sample. Show processing, the annotated image, classes/confidence and previous results.

Expected: the record persists and is visible after refresh. State explicitly that the current verified runtime uses the Pillow heuristic fallback; it is not YOLO inference and does not certify damage.

Fallback: use a built-in sample from the sample list.

## 2:25–3:05 — Construction comparison

Open **Construction**. Select a site and upload the two dated images, then show original images, difference output, visual metrics and history.

Expected: the comparison is persisted. Explain that visual difference is not construction completion percentage.

Fallback: use the existing sample image pair if available; if OpenCV is unavailable, show the labelled Pillow fallback.

## 3:05–3:35 — Boundary analysis

Open **Boundary Review**. Display the sample authorised/demo polygon and run the boundary analysis. Explain that the result is preliminary and requires human GIS/legal verification.

Expected: a possible overlap/concern result is stored without a legal conclusion or fabricated GPS position.

Fallback: use the supplied demo boundary selection.

## 3:35–4:15 — Airspace safety failure

Open **Airspace Safety**. First validate an outside route if desired, then submit a route crossing the demonstration restricted zone. Show the individual checks, reason and persisted history.

Expected: the restricted route returns `FAIL`; the result is not presented as safe for flight. Explain that zones are demonstration data, not official DGCA or DigitalSky restrictions.

Fallback: use the seeded restricted-zone example and refresh the validation history.

## 4:15–5:20 — Medicine delivery simulation

Open **Medicine Delivery**, create a delivery request, assign an available drone and existing mission, and run the safety gate. For a successful path, start and tick the simulation until delivered. Show status, route and simulated battery/telemetry.

Expected: the delivery is persisted and the dashboard counts update. A failed safety gate blocks departure.

Fallback: use an existing delivery; if a drone is unavailable, demonstrate the validation reason rather than bypassing safety.

## 5:20–6:00 — Reports and exports

Open **Reports**. Show persisted summary cards and download at least one CSV, preferably deliveries or validations. Open the downloaded file or show the browser download confirmation.

Expected: CSV rows come from application records, not fabricated totals.

Fallback: use the direct endpoint `/api/v1/reports/export/deliveries.csv` or `/api/v1/deliveries/export.csv` in a browser tab.

## Closing statement

AeroNagar demonstrates an integrated operational workflow for Amaravati: records, evidence, map context, safety reasons and reports in one interface. It remains a demonstration platform with no physical drone connection, no official airspace authority, no legal encroachment decision and no structural certification.
