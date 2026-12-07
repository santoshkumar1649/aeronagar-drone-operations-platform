"""AI-powered aerial inspection upload, analysis, and triage endpoints."""

import json
from pathlib import Path
import shutil
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from .. import config as app_config
from ..config import SAMPLE_DATA_DIR, ensure_directories
from ..config import MAX_IMAGE_UPLOAD_BYTES
from ..database import db_session
from ..schemas import InspectionStatusUpdate
from ..services.ai_inspector import analyze_aerial_image, ensure_sample_aerial_images, get_damage_engine_status, get_yolo_engine_status


router = APIRouter(prefix="/inspections", tags=["AI Inspections"])

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def _serialize_inspection(row) -> dict:
    item = dict(row)
    item["detections"] = json.loads(item.pop("detections_json", "[]"))
    item["metrics"] = json.loads(item.pop("metrics_json", "{}"))
    if item.get("image_filename"):
        item["image_url"] = f"/media/{item['image_filename']}"
    else:
        item["image_url"] = None
    if item.get("annotated_filename"):
        item["annotated_url"] = f"/media/annotated/{item['annotated_filename']}"
    else:
        item["annotated_url"] = None
    metrics = item["metrics"]
    item["inspection_id"] = item["inspection_code"]
    item["model_family"] = metrics.get("model_family", metrics.get("inference_engine"))
    item["model_variant"] = metrics.get("model_variant")
    item["weight_identifier"] = metrics.get("weight_identifier", metrics.get("model"))
    item["detection_engine"] = metrics.get("detection_engine", metrics.get("inference_engine"))
    item["engine_status"] = metrics.get("engine_status")
    item["device"] = metrics.get("device")
    item["image_dimensions"] = metrics.get("image_dimensions")
    item["processing_time_ms"] = metrics.get("processing_time_ms")
    item["total_detection_count"] = metrics.get("total_detection_count", len(item["detections"]))
    item["per_class_detection_counts"] = metrics.get("per_class_detection_counts", {})
    item["inspection_mode"] = metrics.get("inspection_mode", "GENERAL_OBJECT_DETECTION")
    item["result_state"] = metrics.get("result_state", item.get("defect_type"))
    item["human_review_status"] = item.get("status")
    item["damage_model_status"] = metrics.get("damage_model_status")
    item["supported_classes"] = metrics.get("supported_classes", [])
    return item


@router.get("/engine-status")
def inspection_engine_status() -> dict:
    general = get_yolo_engine_status()
    return {
        **general,
        "general_object_detection": general,
        "damage_inspection": get_damage_engine_status(),
    }


@router.get("")
def list_inspections(zone_id: str | None = None, severity: str | None = None) -> list[dict]:
    """List AI aerial inspection findings across Amaravati assets."""
    query = "SELECT * FROM inspections WHERE 1=1"
    params: list[str] = []
    if zone_id:
        query += " AND zone_id = ?"
        params.append(zone_id)
    if severity:
        query += " AND severity = ?"
        params.append(severity.upper())
    query += " ORDER BY id DESC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_serialize_inspection(r) for r in rows]


@router.get("/samples")
def list_sample_aerial_images() -> list[dict]:
    """List built-in Amaravati sample aerial drone frames available for instant AI testing."""
    sample_dir = SAMPLE_DATA_DIR / "sample_images"
    names = ensure_sample_aerial_images(sample_dir)
    metadata = {
        "seed_access_road_crack.png": {
            "zone_id": "Z-SAR-02",
            "asset_name": "Seed Access Road Section-7",
            "latitude": 16.4988,
            "longitude": 80.5290,
            "description": "Pavement surface scan showing longitudinal crack",
        },
        "krishna_embankment_seepage.png": {
            "zone_id": "Z-KRF-03",
            "asset_name": "Krishna Riverfront Embankment Toe",
            "latitude": 16.5452,
            "longitude": 80.5172,
            "description": "Flood embankment scan showing seepage & pooling",
        },
        "rayapudi_substation_thermal.png": {
            "zone_id": "Z-RAY-04",
            "asset_name": "Rayapudi 400kV Transformer Bay-2",
            "latitude": 16.5302,
            "longitude": 80.4912,
            "description": "Thermal IR frame showing elevated transformer hotspot",
        },
    }
    return [
        {"filename": name, **metadata.get(name, {"zone_id": "Z-GOV-01", "asset_name": name})}
        for name in names
    ]


def _save_and_analyze(
    source_path: Path,
    original_filename: str,
    zone_id: str,
    asset_name: str,
    mission_code: str | None,
    latitude: float,
    longitude: float,
    inspection_mode: str,
) -> dict:
    ensure_directories()
    ext = Path(original_filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        ext = ".png"
    uid = uuid.uuid4().hex[:10]
    raw_name = f"raw_{uid}{ext}"
    ann_name = f"ann_{uid}.png"
    raw_path = app_config.UPLOAD_DIR / raw_name
    ann_path = app_config.ANNOTATED_DIR / ann_name

    if source_path != raw_path:
        shutil.copyfile(source_path, raw_path)

    analysis = analyze_aerial_image(raw_path, ann_path, inspection_mode=inspection_mode)

    with db_session() as conn:
        count_row = conn.execute("SELECT COUNT(*) AS cnt FROM inspections").fetchone()
        insp_code = f"INSP-2026-{301 + int(count_row['cnt'])}"
        conn.execute(
            """
            INSERT INTO inspections (
                inspection_code, mission_code, zone_id, asset_name,
                defect_type, severity, confidence, summary, recommended_action,
                latitude, longitude, image_filename, annotated_filename,
                detections_json, metrics_json, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN')
            """,
            (
                insp_code,
                mission_code,
                zone_id,
                asset_name,
                analysis["defect_type"],
                analysis["severity"],
                analysis["confidence"],
                analysis["summary"],
                analysis["recommended_action"],
                latitude,
                longitude,
                raw_name,
                ann_name,
                json.dumps(analysis["detections"]),
                json.dumps(analysis["metrics"]),
            ),
        )
        row = conn.execute(
            "SELECT * FROM inspections WHERE inspection_code = ?",
            (insp_code,),
        ).fetchone()
    return _serialize_inspection(row)


@router.post("/analyze", status_code=201)
async def analyze_uploaded_aerial_image(
    file: UploadFile = File(...),
    zone_id: str = Form("Z-SAR-02"),
    asset_name: str = Form("Amaravati Aerial Survey Frame"),
    mission_code: str | None = Form(None),
    latitude: float = Form(16.5131),
    longitude: float = Form(80.5165),
    inspection_mode: str = Form("AUTO"),
) -> dict:
    """Upload a drone image, run AI defect detection, generate bounding-box overlay, and persist."""
    ext = Path(file.filename or "capture.png").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
        )

    ensure_directories()
    content = await file.read()
    if len(content) > MAX_IMAGE_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"Image exceeds the {MAX_IMAGE_UPLOAD_BYTES // (1024 * 1024)} MB upload limit.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    temp_name = f"tmp_{uuid.uuid4().hex[:10]}{ext}"
    temp_path = app_config.UPLOAD_DIR / temp_name
    temp_path.write_bytes(content)

    try:
        try:
            with Image.open(temp_path) as image:
                image.verify()
        except (UnidentifiedImageError, OSError, ModuleNotFoundError) as exc:
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid readable image.") from exc
        result = _save_and_analyze(
            source_path=temp_path,
            original_filename=file.filename or temp_name,
            zone_id=zone_id,
            asset_name=asset_name,
            mission_code=mission_code,
            latitude=latitude,
            longitude=longitude,
            inspection_mode=inspection_mode,
        )
    finally:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
    return result


@router.post("/analyze-sample/{sample_name}", status_code=201)
def analyze_sample_image(
    sample_name: str,
    zone_id: str = "Z-SAR-02",
    asset_name: str | None = None,
    latitude: float = 16.5131,
    longitude: float = 80.5165,
    inspection_mode: str = "AUTO",
) -> dict:
    """Run AI inspection directly on a built-in Amaravati sample aerial capture."""
    sample_dir = SAMPLE_DATA_DIR / "sample_images"
    ensure_sample_aerial_images(sample_dir)
    safe_name = Path(sample_name).name
    sample_path = sample_dir / safe_name
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample aerial image not found.")
    return _save_and_analyze(
        source_path=sample_path,
        original_filename=safe_name,
        zone_id=zone_id,
        asset_name=asset_name or f"Sample Frame ({safe_name})",
        mission_code="MSN-2026-101",
        latitude=latitude,
        longitude=longitude,
        inspection_mode=inspection_mode,
    )


@router.patch("/{inspection_code}")
def update_inspection_status(inspection_code: str, payload: InspectionStatusUpdate) -> dict:
    """Update inspection triage status (OPEN, ACKNOWLEDGED, RESOLVED)."""
    with db_session() as conn:
        cur = conn.execute(
            "UPDATE inspections SET status = ? WHERE inspection_code = ?",
            (payload.status, inspection_code.upper()),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Inspection record not found.")
        row = conn.execute(
            "SELECT * FROM inspections WHERE inspection_code = ?",
            (inspection_code.upper(),),
        ).fetchone()
    return _serialize_inspection(row)
