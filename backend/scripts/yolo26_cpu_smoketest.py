"""Standalone YOLO26 CPU smoke test; downloads weights only into backend/models."""

import json
import os
import time
from pathlib import Path

from PIL import Image
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = Path(os.getenv("AERONAGAR_YOLO_MODEL", ROOT / "backend" / "models" / "yolo26n.pt"))
IMAGE_PATH = Path(os.getenv("AERONAGAR_YOLO_TEST_IMAGE", ROOT / "sample-data" / "sample_images" / "seed_access_road_crack.png"))
OUTPUT_DIR = ROOT / "backend" / "yolo26-results"


def main() -> None:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(MODEL_PATH))
    started = time.perf_counter()
    result = model.predict(source=str(IMAGE_PATH), device="cpu", verbose=False)[0]
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    names = result.names
    detections = []
    for box in result.boxes:
        class_id = int(box.cls[0])
        detections.append({
            "class_id": class_id,
            "class_name": str(names[class_id]),
            "confidence": round(float(box.conf[0]), 6),
            "bbox_xyxy": [round(float(value), 2) for value in box.xyxy[0].tolist()],
        })
    with Image.open(IMAGE_PATH) as image:
        width, height = image.size
    annotated_path = OUTPUT_DIR / "yolo26n_cpu_annotated.jpg"
    Image.fromarray(result.plot()).save(annotated_path)
    payload = {
        "model": MODEL_PATH.name,
        "device": "cpu",
        "image": str(IMAGE_PATH),
        "image_width": width,
        "image_height": height,
        "inference_time_ms": elapsed_ms,
        "total_detections": len(detections),
        "detections": detections,
        "annotated_image": str(annotated_path),
    }
    (OUTPUT_DIR / "yolo26n_cpu_result.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
