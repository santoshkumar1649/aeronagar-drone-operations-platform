"""FastAPI entrypoint for the AeroNagar Drone Operations Platform."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import CORS_ORIGINS, UPLOAD_DIR, ensure_directories
from .database import init_db
from .routers import analytics, construction, drones, missions, safety
from .seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize directories, SQLite schema, and sample Amaravati dataset."""
    ensure_directories()
    init_db()
    seed_database()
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


@app.get("/health", tags=["System"])
def health_check() -> dict:
    """Service liveness probe."""
    return {"status": "healthy", "service": "aeronagar-backend", "city": "Amaravati"}


API_PREFIX = "/api/v1"
app.include_router(drones.router, prefix=API_PREFIX)
app.include_router(missions.router, prefix=API_PREFIX)
app.include_router(construction.router, prefix=API_PREFIX)
app.include_router(safety.router, prefix=API_PREFIX)
app.include_router(analytics.router, prefix=API_PREFIX)
