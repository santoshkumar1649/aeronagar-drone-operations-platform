"""SQLAlchemy foundation models for the Day 1 data layer."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, create_engine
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
    status: Mapped[str] = mapped_column(String(40), default="READY")
    battery_pct: Mapped[int] = mapped_column(Integer, default=100)


class Mission(Base):
    __tablename__ = "mission_registry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mission_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(40), default="PLANNED")
    drone_code: Mapped[str] = mapped_column(String(32))
    zone_id: Mapped[str] = mapped_column(String(32))


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alert_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    severity: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)


engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_orm() -> None:
    """Create the ORM foundation tables without altering feature tables."""
    Base.metadata.create_all(bind=engine)
