"""SQLite database initialization and connection helpers."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

from .config import DB_PATH


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS drones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    drone_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    model TEXT NOT NULL,
    payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'READY',
    battery_pct INTEGER NOT NULL DEFAULT 100,
    flight_hours REAL NOT NULL DEFAULT 0.0,
    max_wind_mps REAL NOT NULL DEFAULT 12.0,
    assigned_zone TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    altitude_m REAL NOT NULL DEFAULT 0.0,
    last_maintenance TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS missions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mission_code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    mission_type TEXT NOT NULL,
    zone_id TEXT NOT NULL,
    drone_code TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PLANNED',
    altitude_m REAL NOT NULL DEFAULT 75.0,
    speed_mps REAL NOT NULL DEFAULT 9.0,
    scheduled_at TEXT NOT NULL,
    progress_pct INTEGER NOT NULL DEFAULT 0,
    waypoints_json TEXT NOT NULL,
    distance_km REAL NOT NULL DEFAULT 0.0,
    estimated_duration_min REAL NOT NULL DEFAULT 0.0,
    geofence_clearance TEXT NOT NULL DEFAULT 'CLEARED',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_code TEXT NOT NULL UNIQUE,
    mission_code TEXT,
    zone_id TEXT NOT NULL,
    asset_name TEXT NOT NULL,
    defect_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL NOT NULL,
    summary TEXT NOT NULL,
    recommended_action TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    image_filename TEXT,
    annotated_filename TEXT,
    detections_json TEXT NOT NULL DEFAULT '[]',
    metrics_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'OPEN',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS construction_sites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    zone_id TEXT NOT NULL,
    category TEXT NOT NULL,
    contractor TEXT NOT NULL,
    planned_pct REAL NOT NULL,
    actual_pct REAL NOT NULL,
    budget_crore REAL NOT NULL,
    status TEXT NOT NULL,
    target_date TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    last_survey_date TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS safety_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_code TEXT NOT NULL UNIQUE,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    zone_id TEXT NOT NULL,
    drone_code TEXT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS construction_comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comparison_code TEXT NOT NULL UNIQUE,
    site_code TEXT NOT NULL,
    before_date TEXT NOT NULL,
    after_date TEXT NOT NULL,
    before_image_filename TEXT NOT NULL,
    after_image_filename TEXT NOT NULL,
    diff_image_filename TEXT NOT NULL,
    analysis_engine TEXT NOT NULL,
    metrics_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS boundary_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_code TEXT NOT NULL UNIQUE,
    boundary_id TEXT,
    asset_name TEXT NOT NULL,
    authorized_polygon_json TEXT NOT NULL,
    observed_polygon_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PRELIMINARY_REVIEW',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS flight_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    validation_code TEXT NOT NULL UNIQUE,
    mission_id INTEGER,
    mission_code TEXT NOT NULL,
    drone_id INTEGER,
    result TEXT NOT NULL,
    classification TEXT NOT NULL DEFAULT 'UNKNOWN',
    checks_json TEXT NOT NULL DEFAULT '[]',
    route_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS medicine_deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    delivery_code TEXT NOT NULL UNIQUE,
    medicine_name TEXT NOT NULL,
    package_description TEXT NOT NULL,
    pickup_location TEXT NOT NULL,
    destination_location TEXT NOT NULL,
    recipient_details TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'MEDIUM',
    requested_delivery_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'SCHEDULED',
    mission_id INTEGER,
    drone_id INTEGER,
    operator_name TEXT NOT NULL DEFAULT '',
    route_json TEXT NOT NULL DEFAULT '[]',
    progress_pct INTEGER NOT NULL DEFAULT 0,
    battery_pct INTEGER,
    telemetry_json TEXT NOT NULL DEFAULT '{}',
    safety_validation_code TEXT,
    failure_reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with dict-like Row access."""
    target = db_path or DB_PATH
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that commits on success and rolls back on failure."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Create all AeroNagar tables if they do not yet exist."""
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        validation_columns = {row[1] for row in conn.execute("PRAGMA table_info(flight_validations)").fetchall()}
        if "classification" not in validation_columns:
            conn.execute("ALTER TABLE flight_validations ADD COLUMN classification TEXT NOT NULL DEFAULT 'UNKNOWN'")
