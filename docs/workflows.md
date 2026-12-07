# AeroNagar architecture and workflow diagrams

All diagrams describe the implemented demonstration system. Seeded zones, telemetry and movement are simulated. The image-analysis and geospatial fallbacks are labelled where relevant.

## Frontend/backend/database interaction

```mermaid
sequenceDiagram
    participant U as Operator
    participant SPA as React SPA
    participant API as FastAPI
    participant DB as SQLite records
    participant FS as Media storage
    U->>SPA: Open page or submit form
    SPA->>API: GET/POST/PATCH API request
    API->>DB: Read or persist record
    API->>FS: Read/write image when applicable
    API-->>SPA: JSON result or error
    SPA-->>U: Status, table, map or annotation
```

## Mission lifecycle

```mermaid
stateDiagram-v2
    [*] --> PLANNED
    PLANNED --> IN_PROGRESS: start/simulate
    IN_PROGRESS --> COMPLETED: simulation reaches end
    PLANNED --> CANCELLED: cancel
    IN_PROGRESS --> CANCELLED: cancel
    COMPLETED --> [*]
    CANCELLED --> [*]
```

Mission start also checks the assigned drone, operator, route and safety conditions. A failed safety result must not be presented as safe for flight.

## Image inspection workflow

```mermaid
flowchart TD
    A[Upload image or choose sample] --> B{Valid image?}
    B -- No --> E[Return validation error]
    B -- Yes --> C{YOLO/OpenCV available?}
    C -- Yes --> D[Use compatible real model or CV path]
    C -- No --> F[Pillow heuristic fallback]
    D --> G[Class, confidence and bounding box output]
    F --> H[Heuristic labels and annotated image]
    G --> I[Persist inspection and detections]
    H --> I
    I --> J[Display image, result and history]
```

Current verified runtime follows the fallback branch. It does not claim YOLO inference or structural crack certification.

## Construction comparison workflow

```mermaid
flowchart TD
    A[Select construction site] --> B[Upload earlier dated image]
    B --> C[Upload later dated image]
    C --> D{OpenCV installed?}
    D -- Yes --> E[OpenCV alignment/difference path]
    D -- No --> F[Pillow pixel-difference fallback]
    E --> G[Difference image and metrics]
    F --> G
    G --> H[Persist image references and comparison]
    H --> I[Show originals, output and history]
    G -.-> N[Metric is not a completion percentage]
```

## Airspace safety validation

```mermaid
flowchart TD
    A[Proposed mission route] --> B[Parse GeoJSON/demo zones]
    B --> C{Geometry valid?}
    C -- No --> F[FAIL with validation reason]
    C -- Yes --> D[Check restricted intersections]
    D --> E[Check caution intersections]
    E --> G[Check drone, battery, operator and required fields]
    G --> H{Outcome}
    H --> I[PASS: no recorded blocking condition]
    H --> J[WARNING: caution or non-blocking concern]
    H --> F
    I --> K[Persist validation]
    J --> K
    F --> K
    K --> L[Create alert when relevant and show history]
```

Zones are demonstration data, not official regulatory airspace. A PASS is not a flight authorisation.

## Medicine delivery simulation

```mermaid
stateDiagram-v2
    [*] --> SCHEDULED
    SCHEDULED --> ASSIGNED: assign available drone and mission
    ASSIGNED --> READY_FOR_DEPARTURE: safety validation PASS/WARNING accepted
    ASSIGNED --> FAILED: safety validation FAIL
    READY_FOR_DEPARTURE --> IN_TRANSIT: start simulation
    IN_TRANSIT --> DELIVERED: route ticks reach destination
    IN_TRANSIT --> FAILED: simulation error or explicit failure
    SCHEDULED --> CANCELLED: cancel
    ASSIGNED --> CANCELLED: cancel
    READY_FOR_DEPARTURE --> CANCELLED: cancel
    DELIVERED --> [*]
    FAILED --> [*]
    CANCELLED --> [*]
```

Telemetry, route movement and battery changes are simulated application state. No physical medicine delivery occurs.
