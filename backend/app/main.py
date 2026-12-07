"""FastAPI entrypoint for the AeroNagar Drone Operations Platform."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import CORS_ORIGINS, SAMPLE_DATA_DIR, UPLOAD_DIR, ensure_directories
from .database import init_db
from .models import init_orm
from .day2_seed import seed_day2_data
from .routers import airspace, analytics, construction, day1, day2_alerts, day2_dashboard, day2_drones, day2_missions, deliveries, drones, encroachment, gis, inspections, missions, reports, safety
from .seed import seed_database
from .services.ai_inspector import ensure_sample_aerial_images


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize directories, SQLite schema, sample imagery, and Amaravati dataset."""
    ensure_directories()
    ensure_sample_aerial_images(SAMPLE_DATA_DIR / "sample_images")
    init_db()
    init_orm()
    seed_database()
    seed_day2_data()
    yield


app = FastAPI(
    title="AeroNagar — Amaravati Drone Operations API",
    description=(
        "AI-powered drone operations, infrastructure monitoring, geospatial intelligence, "
        "construction progress tracking, and safety management platform for Amaravati."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ensure_directories()
app.mount("/media", StaticFiles(directory=str(UPLOAD_DIR)), name="media")
app.include_router(day1.router)
app.include_router(day2_dashboard.router)
app.include_router(day2_drones.router)
app.include_router(day2_missions.router)
app.include_router(day2_alerts.router)


@app.get("/health", tags=["System"])
def health_check() -> dict:
    """Service liveness probe."""
    return {"status": "healthy", "service": "aeronagar-backend", "city": "Amaravati"}


API_PREFIX = "/api/v1"
app.include_router(drones.router, prefix=API_PREFIX)
app.include_router(missions.router, prefix=API_PREFIX)
app.include_router(inspections.router, prefix=API_PREFIX)
app.include_router(construction.router, prefix=API_PREFIX)
app.include_router(safety.router, prefix=API_PREFIX)
app.include_router(gis.router, prefix=API_PREFIX)
app.include_router(encroachment.router, prefix=API_PREFIX)
app.include_router(airspace.router, prefix=API_PREFIX)
app.include_router(analytics.router, prefix=API_PREFIX)
app.include_router(deliveries.router, prefix=API_PREFIX)
app.include_router(reports.router, prefix=API_PREFIX)
