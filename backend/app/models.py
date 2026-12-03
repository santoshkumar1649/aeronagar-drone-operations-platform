"""SQLAlchemy models and session configuration for AeroNagar."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Float, Integer, String, Text, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import DB_PATH


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    role: Mapped[str] = mapped_column(String(80), default="operator")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Drone(Base):
    __tablename__ = "drone_registry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    drone_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(32), default="IDLE")
    battery_level: Mapped[int] = mapped_column(Integer, default=100)
    battery_pct: Mapped[int] = mapped_column(Integer, default=100)
    latitude: Mapped[float] = mapped_column(Float, default=16.5131)
    longitude: Mapped[float] = mapped_column(Float, default=80.5165)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Mission(Base):
    __tablename__ = "mission_registry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mission_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(160))
    mission_type: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(32), default="PENDING")
    priority: Mapped[str] = mapped_column(String(16), default="MEDIUM")
    assigned_drone_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    operator_name: Mapped[str] = mapped_column(String(120), default="")
    start_location: Mapped[str] = mapped_column(String(255))
    destination: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    route_json: Mapped[str] = mapped_column(String(4000), default="[]")
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)
    current_latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    altitude_m: Mapped[float] = mapped_column(Float, default=0.0)
    flight_status: Mapped[str] = mapped_column(String(32), default="GROUND")
    battery_level: Mapped[int] = mapped_column(Integer, default=100)
    simulation_step: Mapped[int] = mapped_column(Integer, default=0)
    # Legacy compatibility columns retained while the existing SQLite tables migrate.
    drone_code: Mapped[str] = mapped_column(String(32), default="")
    zone_id: Mapped[str] = mapped_column(String(32), default="")


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(32), default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    alert_code: Mapped[str] = mapped_column(String(32), default=lambda: f"D2-{uuid4().hex[:10].upper()}")


engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_orm() -> None:
    """Create ORM tables without modifying or deleting existing databases."""
    Base.metadata.create_all(bind=engine)
    required_columns = {
        "drone_registry": {
            "battery_level": "INTEGER NOT NULL DEFAULT 100",
            "latitude": "REAL NOT NULL DEFAULT 16.5131",
            "longitude": "REAL NOT NULL DEFAULT 80.5165",
            "last_seen": "TEXT NOT NULL DEFAULT '1970-01-01 00:00:00'",
        },
        "mission_registry": {
            "mission_type": "TEXT NOT NULL DEFAULT 'GENERAL'",
            "priority": "TEXT NOT NULL DEFAULT 'MEDIUM'",
            "assigned_drone_id": "INTEGER",
            "operator_name": "TEXT NOT NULL DEFAULT ''",
            "start_location": "TEXT NOT NULL DEFAULT ''",
            "destination": "TEXT NOT NULL DEFAULT ''",
            "created_at": "TEXT NOT NULL DEFAULT '1970-01-01 00:00:00'",
            "route_json": "TEXT NOT NULL DEFAULT '[]'",
            "progress_pct": "INTEGER NOT NULL DEFAULT 0",
            "current_latitude": "REAL",
            "current_longitude": "REAL",
            "altitude_m": "REAL NOT NULL DEFAULT 0",
            "flight_status": "TEXT NOT NULL DEFAULT 'GROUND'",
            "battery_level": "INTEGER NOT NULL DEFAULT 100",
            "simulation_step": "INTEGER NOT NULL DEFAULT 0",
        },
        "alerts": {
            "status": "TEXT NOT NULL DEFAULT 'PENDING'",
            "created_at": "TEXT NOT NULL DEFAULT '1970-01-01 00:00:00'",
        },
    }
    with engine.begin() as connection:
        inspector = inspect(connection)
        for table, columns in required_columns.items():
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, definition in columns.items():
                if name not in existing:
                    connection.execute(text(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {definition}'))
