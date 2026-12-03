"""AI-powered aerial imagery inspection & annotated defect detection service."""

from pathlib import Path
from collections import Counter
import shutil
from threading import Lock
from time import perf_counter
from PIL import Image, ImageDraw, ImageFilter, ImageStat

try:
    import cv2
except ImportError:  # OpenCV is optional until the environment supports it.
    cv2 = None

try:
    from ultralytics import YOLO
except ImportError:  # Ultralytics is optional until a compatible runtime is available.
    YOLO = None

from ..config import (
    DAMAGE_MODEL_CLASSES,
    DAMAGE_MODEL_PATH,
    DAMAGE_MODEL_VARIANT,
    YOLO_DEVICE,
    YOLO_MODEL_PATH,
    YOLO_MODEL_VARIANT,
)


_YOLO_MODEL = None
_YOLO_MODEL_KEY: str | None = None
_YOLO_INIT_ERROR: str | None = None
_YOLO_LOCK = Lock()
_DAMAGE_MODEL = None
_DAMAGE_MODEL_KEY: str | None = None
_DAMAGE_INIT_ERROR: str | None = None
_DAMAGE_LOCK = Lock()

DAMAGE_INSPECTION_MODE = "INFRASTRUCTURE_DAMAGE"
DAMAGE_UNAVAILABLE_MESSAGE = "Damage inspection cannot currently run because no specialized damage model is configured."
DAMAGE_NO_CANDIDATES_MESSAGE = (
    "No damage candidates were detected by the configured model. "
    "This does not confirm that the infrastructure is undamaged."
)


DEFECT_ACTIONS = {
    "SURFACE_CRACK": (
        "Longitudinal structural crack or pavement fissure detected via edge-contrast analysis.",
        "Schedule civil structural patching and seal expansion joints before monsoon runoff.",
    ),
    "WATERLOGGING_EROSION": (
        "Sub-surface moisture pooling / riverbank toe erosion signature identified.",
        "Deploy dewatering pumps and reinforce riprap drainage embankment immediately.",
    ),
    "THERMAL_HOTSPOT": (
        "Elevated thermal intensity signature detected on substation / equipment bay.",
        "Dispatch electrical maintenance engineer for infrared load-balancing check.",
    ),
    "SCAFFOLD_ANOMALY": (
        "Irregular structural framing / high-density edge discontinuity on active construction deck.",
        "Alert Amaravati site safety officer to verify perimeter guardrails and tie-offs.",
    ),
    "NOMINAL_CONDITION": (
        "Aerial scan shows uniform surface integrity with no critical anomalies.",
        "Archive survey frame to baseline construction timeline; no immediate action required.",
    ),
}


def _severity_color(severity: str) -> tuple[int, int, int]:
    return {
        "CRITICAL": (239, 68, 68),
        "HIGH": (249, 115, 22),
        "MEDIUM": (234, 179, 8),
        "LOW": (34, 197, 94),
    }.get(severity, (56, 189, 248))


def analyze_aerial_image(
    image_path: Path,
    annotated_output_path: Path,
    inspection_mode: str = "AUTO",
) -> dict:
    """Analyze an image with optional YOLO, otherwise use the existing CV fallback.

    The fallback is deliberately reported as a heuristic anomaly detector. It is not
    presented as a pretrained object detector or as proof of encroachment, progress,
    or structural damage.
    """
    mode = inspection_mode.upper().strip()
    if mode == DAMAGE_INSPECTION_MODE:
        return _analyze_with_damage_model(image_path, annotated_output_path)

    yolo_result = _analyze_with_yolo(image_path, annotated_output_path)
    if yolo_result is not None:
        return yolo_result

    with Image.open(image_path) as raw_img:
        rgb_img = raw_img.convert("RGB")
        width, height = rgb_img.size

        # Resize working copy for fast deterministic grid feature extraction
        work_w, work_h = 320, 240
        small = rgb_img.resize((work_w, work_h))
        gray = small.convert("L")
        edges = gray.filter(ImageFilter.FIND_EDGES)

        edge_stat = ImageStat.Stat(edges)
        gray_stat = ImageStat.Stat(gray)
        edge_mean = float(edge_stat.mean[0])
        contrast_std = float(gray_stat.stddev[0])

        get_px = getattr(small, "get_flattened_data", small.getdata)
        get_edges = getattr(edges, "get_flattened_data", edges.getdata)
        pixels = list(get_px())
        edge_pixels = list(get_edges())
        total_px = len(pixels)

        dark_fissure_px = 0
        moisture_px = 0
        thermal_hot_px = 0
        rust_px = 0

        for r, g, b in pixels:
            if r < 68 and g < 68 and b < 72:
                dark_fissure_px += 1
            if b > r + 18 and b > 95 and g >= r:
                moisture_px += 1
            if r > 185 and r > b + 75 and g < 185:
                thermal_hot_px += 1
            if 125 <= r <= 205 and 60 <= g <= 120 and b < 75:
                rust_px += 1

        dark_ratio = dark_fissure_px / total_px
        moisture_ratio = moisture_px / total_px
        thermal_ratio = thermal_hot_px / total_px
        rust_ratio = rust_px / total_px
        edge_density = sum(1 for e in edge_pixels if e > 48) / total_px

        # Determine primary defect classification
        mode = inspection_mode.upper()
        if mode in DEFECT_ACTIONS and mode != "AUTO":
            defect_type = mode
        elif thermal_ratio > 0.015:
            defect_type = "THERMAL_HOTSPOT"
        elif moisture_ratio > 0.08:
            defect_type = "WATERLOGGING_EROSION"
        elif dark_ratio >= 0.004 and edge_density >= 0.02:
            defect_type = "SURFACE_CRACK"
        elif edge_density > 0.16 or rust_ratio > 0.06:
            defect_type = "SCAFFOLD_ANOMALY"
        else:
            defect_type = "NOMINAL_CONDITION"

        # Score an 8x6 grid to localize the top anomaly regions
        cols, rows = 8, 6
        cell_w = work_w // cols
        cell_h = work_h // rows
        scored_cells: list[tuple[float, int, int]] = []

        for row in range(rows):
            for col in range(cols):
                score = 0.0
                for py in range(row * cell_h, (row + 1) * cell_h):
                    row_offset = py * work_w
                    for px in range(col * cell_w, (col + 1) * cell_w):
                        idx = row_offset + px
                        r, g, b = pixels[idx]
                        e = edge_pixels[idx]
                        if defect_type == "THERMAL_HOTSPOT" and r > 185 and r > b + 75 and g < 185:
                            score += 2.6
                        elif defect_type == "WATERLOGGING_EROSION" and b > r + 15 and b > 90:
                            score += 2.2
                        elif defect_type == "SURFACE_CRACK" and (r < 75 and g < 75) and e > 30:
                            score += 2.5
                        elif e > 55:
                            score += 1.0
                norm_score = score / (cell_w * cell_h)
                scored_cells.append((norm_score, col, row))

        scored_cells.sort(reverse=True, key=lambda item: item[0])

        # Compute overall severity & confidence
        peak_score = scored_cells[0][0] if scored_cells else 0.0
        if defect_type == "NOMINAL_CONDITION":
            severity = "LOW"
            confidence = round(min(0.96, 0.78 + (1.0 - edge_density) * 0.15), 2)
        else:
            intensity = peak_score + edge_density * 1.4 + thermal_ratio * 2.0 + moisture_ratio * 1.5
            if intensity >= 0.75 or thermal_ratio > 0.14 or moisture_ratio > 0.22:
                severity = "CRITICAL"
            elif intensity >= 0.48:
                severity = "HIGH"
            else:
                severity = "MEDIUM"
            confidence = round(min(0.97, max(0.74, 0.72 + intensity * 0.26)), 2)

        detections: list[dict] = []
        top_boxes = 1 if defect_type == "NOMINAL_CONDITION" else min(3, len(scored_cells))
        scale_x = width / work_w
        scale_y = height / work_h

        for idx in range(top_boxes):
            cell_score, col, row = scored_cells[idx]
            if idx > 0 and cell_score < 0.08:
                continue
            x1 = max(8, int((col * cell_w - 6) * scale_x))
            y1 = max(8, int((row * cell_h - 6) * scale_y))
            x2 = min(width - 8, int(((col + 1) * cell_w + 6) * scale_x))
            y2 = min(height - 8, int(((row + 1) * cell_h + 6) * scale_y))
            detections.append(
                {
                    "label": defect_type,
                    "confidence": round(max(0.68, min(0.98, confidence - idx * 0.05)), 2),
                    "bbox": [x1, y1, x2, y2],
                }
            )

        # Render annotated image overlay
        annotated = rgb_img.copy()
        draw = ImageDraw.Draw(annotated)
        color = _severity_color(severity)
        line_w = max(3, width // 220)

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            draw.rectangle([x1, y1, x2, y2], outline=color, width=line_w)
            tag = f"{det['label']} ({int(det['confidence'] * 100)}%)"
            tag_h = 22
            tag_w = min(width - x1, len(tag) * 7 + 14)
            ty = max(0, y1 - tag_h)
            draw.rectangle([x1, ty, x1 + tag_w, ty + tag_h], fill=color)
            draw.text((x1 + 6, ty + 5), tag, fill=(15, 23, 42))

        banner_text = f"AERONAGAR AI | {defect_type} | SEVERITY: {severity} | CONF: {int(confidence * 100)}%"
        draw.rectangle([0, height - 28, width, height], fill=(15, 23, 42))
        draw.text((10, height - 20), banner_text, fill=(248, 250, 252))

        annotated_output_path.parent.mkdir(parents=True, exist_ok=True)
        annotated.save(annotated_output_path, format="PNG")

    summary, action = DEFECT_ACTIONS[defect_type]
    return {
        "defect_type": defect_type,
        "severity": severity,
        "confidence": confidence,
        "summary": summary,
        "recommended_action": action,
        "detections": detections,
        "metrics": {
            "model": "AeroNagar CV anomaly heuristic (YOLO unavailable)",
            "inference_engine": "Pillow edge/color analysis",
            "detection_engine": "Pillow heuristic anomaly detector",
            "engine_status": get_yolo_engine_status()["status"],
            "device": "cpu",
            "processing_time_ms": None,
            "total_detection_count": len(detections),
            "per_class_detection_counts": {defect_type: len(detections)},
            "opencv_available": cv2 is not None,
            "yolo_available": YOLO is not None,
            "resolution": f"{width}x{height}",
            "edge_density": round(edge_density, 3),
            "edge_mean": round(edge_mean, 2),
            "contrast_stddev": round(contrast_std, 2),
            "dark_fissure_ratio": round(dark_ratio, 3),
            "moisture_ratio": round(moisture_ratio, 3),
            "thermal_hotspot_ratio": round(thermal_ratio, 3),
            "inspection_mode": "GENERAL_OBJECT_DETECTION_FALLBACK",
            "result_state": "HEURISTIC_ANOMALY_RESULT",
        },
    }


def _unavailable_damage_result(image_path: Path, annotated_output_path: Path, status: dict) -> dict:
    """Persist a transparent unavailable result without producing fake damage output."""
    annotated_output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(image_path, annotated_output_path)
    with Image.open(image_path) as image:
        width, height = image.size
    return {
        "defect_type": "DAMAGE_MODEL_UNAVAILABLE",
        "severity": "NOT_ASSESSED",
        "confidence": 0.0,
        "summary": DAMAGE_UNAVAILABLE_MESSAGE,
        "recommended_action": "Configure and validate a specialized infrastructure damage model before running this mode.",
        "detections": [],
        "metrics": {
            "inspection_mode": DAMAGE_INSPECTION_MODE,
            "result_state": "DAMAGE_MODEL_UNAVAILABLE",
            "damage_model_status": status["status"],
            "damage_model_name": status.get("model_name"),
            "damage_model_supported_classes": list(DAMAGE_MODEL_CLASSES),
            "model": status.get("model_name"),
            "model_family": "Specialized infrastructure damage detector",
            "model_variant": DAMAGE_MODEL_VARIANT or None,
            "inference_engine": "Specialized infrastructure damage model (not run)",
            "detection_engine": "Specialized infrastructure damage model (not run)",
            "engine_status": status["status"],
            "device": YOLO_DEVICE,
            "resolution": f"{width}x{height}",
            "image_dimensions": {"width": width, "height": height},
            "processing_time_ms": None,
            "total_detection_count": 0,
            "per_class_detection_counts": {},
            "annotated_output_available": False,
        },
    }


def _analyze_with_damage_model(image_path: Path, annotated_output_path: Path) -> dict:
    status = get_damage_engine_status()
    if status["status"] != "READY":
        return _unavailable_damage_result(image_path, annotated_output_path, status)
    try:
        model_path = Path(DAMAGE_MODEL_PATH).expanduser().resolve()
        model = _get_damage_model(model_path)
        start = perf_counter()
        results = model.predict(source=str(image_path), device=YOLO_DEVICE, verbose=False)
        processing_time_ms = round((perf_counter() - start) * 1000, 2)
        result = results[0]
        names = result.names
        supported_classes = sorted(str(value) for value in (names.values() if isinstance(names, dict) else names))
        configured_classes = set(DAMAGE_MODEL_CLASSES)
        detections = []
        for box in result.boxes:
            class_id = int(box.cls[0])
            class_name = str(names[class_id])
            if configured_classes and class_name not in configured_classes:
                continue
            detections.append({
                "class_id": class_id,
                "class_name": class_name,
                "label": class_name,
                "confidence": round(float(box.conf[0]), 4),
                "bbox": [round(float(value), 2) for value in box.xyxy[0].tolist()],
            })
        annotated_output_path.parent.mkdir(parents=True, exist_ok=True)
        result.save(filename=str(annotated_output_path))
        with Image.open(image_path) as image:
            width, height = image.size
        found = bool(detections)
        return {
            "defect_type": "DAMAGE_CANDIDATES_FOUND" if found else "NO_DAMAGE_CANDIDATES_DETECTED",
            "severity": "NOT_ASSESSED",
            "confidence": max((item["confidence"] for item in detections), default=0.0),
            "summary": "Damage candidate regions detected by the configured specialized model." if found else DAMAGE_NO_CANDIDATES_MESSAGE,
            "recommended_action": "Send candidate regions for qualified human review; model output is not a structural safety certification.",
            "detections": detections,
            "metrics": {
                "inspection_mode": DAMAGE_INSPECTION_MODE,
                "result_state": "DAMAGE_CANDIDATES_FOUND" if found else "NO_DAMAGE_CANDIDATES_DETECTED",
                "damage_model_status": "READY",
                "damage_model_name": model_path.name,
                "model": model_path.name,
                "model_family": "Specialized infrastructure damage detector",
                "model_variant": DAMAGE_MODEL_VARIANT or model_path.stem,
                "weight_identifier": str(model_path),
                "inference_engine": "Specialized infrastructure damage model",
                "detection_engine": "Specialized infrastructure damage model",
                "engine_status": "READY",
                "device": YOLO_DEVICE,
                "resolution": f"{width}x{height}",
                "image_dimensions": {"width": width, "height": height},
                "processing_time_ms": processing_time_ms,
                "total_detection_count": len(detections),
                "per_class_detection_counts": dict(Counter(item["class_name"] for item in detections)),
                "supported_classes": supported_classes,
                "annotated_output_available": True,
            },
        }
    except Exception as exc:
        global _DAMAGE_INIT_ERROR
        _DAMAGE_INIT_ERROR = str(exc)
        status = get_damage_engine_status()
        return _unavailable_damage_result(image_path, annotated_output_path, {**status, "status": "MODEL LOAD FAILED"})


def _get_damage_model(model_path: Path):
    global _DAMAGE_MODEL, _DAMAGE_MODEL_KEY, _DAMAGE_INIT_ERROR
    key = str(model_path)
    with _DAMAGE_LOCK:
        if _DAMAGE_MODEL is None or _DAMAGE_MODEL_KEY != key:
            _DAMAGE_MODEL = YOLO(key)
            _DAMAGE_MODEL_KEY = key
            _DAMAGE_INIT_ERROR = None
    return _DAMAGE_MODEL


def get_damage_engine_status() -> dict:
    model_path = Path(DAMAGE_MODEL_PATH).expanduser() if DAMAGE_MODEL_PATH else None
    base = {
        "status": "MODEL NOT CONFIGURED" if not model_path else "MODEL WEIGHTS MISSING",
        "model_name": model_path.name if model_path else None,
        "model_variant": DAMAGE_MODEL_VARIANT or None,
        "model_family": "Specialized infrastructure damage detector",
        "device": YOLO_DEVICE,
        "weights_available": bool(model_path and model_path.is_file()),
        "supported_classes": list(DAMAGE_MODEL_CLASSES),
    }
    if YOLO is None:
        return {**base, "status": "MODEL LOAD FAILED", "detail": "Ultralytics is not installed in the active environment."}
    if not model_path:
        return {**base, "detail": "Set AERONAGAR_DAMAGE_MODEL to specialized model weights."}
    if not model_path.is_file():
        return {**base, "detail": str(DAMAGE_MODEL_PATH)}
    if _DAMAGE_INIT_ERROR:
        return {**base, "status": "MODEL LOAD FAILED", "detail": _DAMAGE_INIT_ERROR}
    return {**base, "status": "READY", "detail": str(model_path)}


def _analyze_with_yolo(image_path: Path, annotated_output_path: Path) -> dict | None:
    """Run the configured model once per process and explicitly report its status."""
    status = get_yolo_engine_status()
    if status["status"] != "YOLO26 READY":
        return None
    model_path = Path(YOLO_MODEL_PATH).expanduser().resolve()
    try:
        model = _get_yolo_model(model_path)
        start = perf_counter()
        results = model.predict(source=str(image_path), device=YOLO_DEVICE, verbose=False)
        processing_time_ms = round((perf_counter() - start) * 1000, 2)
        result = results[0]
        names = result.names
        detections = []
        for box in result.boxes:
            coords = [round(float(value), 2) for value in box.xyxy[0].tolist()]
            class_id = int(box.cls[0])
            detections.append({
                "class_id": class_id,
                "class_name": str(names[class_id]),
                "label": str(names[class_id]),
                "confidence": round(float(box.conf[0]), 4),
                "bbox": coords,
            })
        annotated_output_path.parent.mkdir(parents=True, exist_ok=True)
        result.save(filename=str(annotated_output_path))
        with Image.open(image_path) as image:
            width, height = image.size
        top = max(detections, key=lambda item: item["confidence"], default=None)
        return {
            "defect_type": top["label"] if top else "NO_OBJECTS_DETECTED",
            "severity": "LOW",
            "confidence": top["confidence"] if top else 0.0,
            "summary": "Objects detected by the configured local pretrained YOLO model.",
            "recommended_action": "Review detections with an appropriately qualified operator; model output is not a condition assessment.",
            "detections": detections,
            "metrics": {
                "model": model_path.name,
                "model_family": "Ultralytics YOLO",
                "model_variant": YOLO_MODEL_VARIANT,
                "weight_identifier": str(model_path),
                "inference_engine": "Ultralytics YOLO26",
                "detection_engine": "Ultralytics YOLO26",
                "engine_status": "YOLO26 READY",
                "device": YOLO_DEVICE,
                "resolution": f"{width}x{height}",
                "image_dimensions": {"width": width, "height": height},
                "processing_time_ms": processing_time_ms,
                "total_detection_count": len(detections),
                "per_class_detection_counts": dict(Counter(det["class_name"] for det in detections)),
                "supported_classes": sorted({str(names[int(box.cls[0])]) for box in result.boxes}),
                "inspection_mode": "GENERAL_OBJECT_DETECTION",
                "result_state": "OBJECTS_DETECTED" if detections else "NO_OBJECTS_DETECTED",
            },
        }
    except Exception as exc:
        global _YOLO_INIT_ERROR
        _YOLO_INIT_ERROR = str(exc)
        return None


def _get_yolo_model(model_path: Path):
    global _YOLO_MODEL, _YOLO_MODEL_KEY, _YOLO_INIT_ERROR
    key = str(model_path)
    with _YOLO_LOCK:
        if _YOLO_MODEL is None or _YOLO_MODEL_KEY != key:
            _YOLO_MODEL = YOLO(key)
            _YOLO_MODEL_KEY = key
            _YOLO_INIT_ERROR = None
    return _YOLO_MODEL


def get_yolo_engine_status() -> dict:
    """Return a truthful readiness state without loading weights on every request."""
    model_path = Path(YOLO_MODEL_PATH).expanduser() if YOLO_MODEL_PATH else None
    base = {
        "model_family": "Ultralytics YOLO",
        "model_variant": YOLO_MODEL_VARIANT,
        "model_name": model_path.name if model_path else None,
        "device": YOLO_DEVICE,
        "detection_engine": "Ultralytics YOLO26",
        "weights_available": bool(model_path and model_path.is_file()),
    }
    if YOLO is None:
        return {**base, "status": "YOLO26 NOT INSTALLED", "detail": "Install the isolated YOLO environment."}
    if not model_path or not model_path.is_file():
        return {**base, "status": "MODEL WEIGHTS MISSING", "detail": str(YOLO_MODEL_PATH)}
    if _YOLO_INIT_ERROR:
        return {**base, "status": "MODEL INITIALIZATION FAILED", "detail": _YOLO_INIT_ERROR}
    return {**base, "status": "YOLO26 READY", "detail": str(model_path)}


def ensure_sample_aerial_images(sample_images_dir: Path) -> list[str]:
    """Create deterministic synthetic Amaravati aerial drone frames for instant testing."""
    sample_images_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []

    # 1. Seed Access Road Asphalt Crack Sample
    road_path = sample_images_dir / "seed_access_road_crack.png"
    if not road_path.exists():
        img = Image.new("RGB", (640, 420), (105, 112, 120))
        draw = ImageDraw.Draw(img)
        # Road shoulder and lane markings
        draw.rectangle([0, 0, 640, 55], fill=(92, 118, 72))
        draw.rectangle([0, 365, 640, 420], fill=(92, 118, 72))
        for x in range(20, 620, 80):
            draw.rectangle([x, 204, x + 42, 214], fill=(235, 235, 225))
        # Dark longitudinal & branching asphalt crack
        draw.line([(160, 110), (245, 148), (330, 140), (430, 178), (500, 165)], fill=(22, 24, 28), width=7)
        draw.line([(245, 148), (285, 195), (310, 235)], fill=(28, 30, 34), width=5)
        draw.line([(430, 178), (470, 225)], fill=(25, 27, 30), width=4)
        img.save(road_path)
    generated.append(road_path.name)

    # 2. Krishna Riverfront Seepage & Erosion Sample
    river_path = sample_images_dir / "krishna_embankment_seepage.png"
    if not river_path.exists():
        img = Image.new("RGB", (640, 420), (146, 134, 108))
        draw = ImageDraw.Draw(img)
        # Embankment riprap and waterlogged pooling
        draw.polygon([(0, 0), (640, 0), (640, 145), (0, 175)], fill=(45, 118, 175))
        draw.ellipse([190, 165, 430, 305], fill=(38, 108, 168))
        draw.ellipse([235, 190, 385, 275], fill=(28, 92, 150))
        for x in range(40, 600, 45):
            draw.rectangle([x, 140, x + 28, 162], fill=(120, 115, 105), outline=(75, 72, 68))
        img.save(river_path)
    generated.append(river_path.name)

    # 3. Rayapudi Substation Thermal Hotspot Sample
    thermal_path = sample_images_dir / "rayapudi_substation_thermal.png"
    if not thermal_path.exists():
        img = Image.new("RGB", (640, 420), (42, 54, 88))
        draw = ImageDraw.Draw(img)
        # Transformer bays
        for bx in (90, 260, 430):
            draw.rectangle([bx, 110, bx + 110, 290], fill=(70, 88, 128), outline=(120, 140, 175), width=3)
        # Thermal hotspot anomaly on center transformer bushing
        draw.ellipse([275, 135, 365, 225], fill=(235, 72, 36))
        draw.ellipse([295, 155, 345, 205], fill=(252, 165, 38))
        img.save(thermal_path)
    generated.append(thermal_path.name)

    return generated
