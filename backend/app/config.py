"""Application configuration and filesystem paths for AeroNagar."""

from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent
SAMPLE_DATA_DIR = REPO_ROOT / "sample-data"
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))).resolve()
ANNOTATED_DIR = UPLOAD_DIR / "annotated"
DB_PATH = Path(os.getenv("AERONAGAR_DB_PATH", str(BASE_DIR / "aeronagar.db"))).resolve()
MAX_IMAGE_UPLOAD_BYTES = int(os.getenv("AERONAGAR_MAX_IMAGE_UPLOAD_BYTES", str(10 * 1024 * 1024)))
YOLO_MODEL_PATH = os.getenv("AERONAGAR_YOLO_MODEL", str(BASE_DIR / "models" / "yolo26n.pt"))
YOLO_MODEL_VARIANT = os.getenv("AERONAGAR_YOLO_MODEL_VARIANT", "YOLO26n")
# CPU is intentional for the first release; keep this explicit until a GPU
# execution path is designed and tested separately.
YOLO_DEVICE = "cpu"
DAMAGE_MODEL_PATH = os.getenv("AERONAGAR_DAMAGE_MODEL", "").strip()
DAMAGE_MODEL_VARIANT = os.getenv("AERONAGAR_DAMAGE_MODEL_VARIANT", "").strip()
DAMAGE_MODEL_CLASSES = tuple(
    item.strip() for item in os.getenv("AERONAGAR_DAMAGE_MODEL_CLASSES", "").split(",") if item.strip()
)

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
    ).split(",")
    if origin.strip()
]


def ensure_directories() -> None:
    """Create runtime upload and annotated media directories if missing."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)
