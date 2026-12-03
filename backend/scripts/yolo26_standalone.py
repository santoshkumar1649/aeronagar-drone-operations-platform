"""Standalone YOLO26 CPU smoke test for AeroNagar.

Usage (from the repository root):
    backend\\.venv-yolo\\Scripts\\python.exe backend\\scripts\\yolo26_standalone.py \
        --image sample-data\\sample_images\\seed_access_road_crack.png

The script deliberately emits structured JSON and writes an annotated PNG so
that model execution can be verified independently of FastAPI.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter

from PIL import Image
from ultralytics import YOLO


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = REPO_ROOT / "backend" / "models" / "yolo26n.pt"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "backend" / "yolo26-results"


def run(image_path: Path, model_path: Path, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)

    # Ultralytics downloads the official pretrained asset when given its name.
    # Running from backend/models keeps the downloaded weight outside Git.
    if model_path.is_file():
        model = YOLO(str(model_path))
    else:
        model = YOLO("yolo26n.pt")
        downloaded = Path(getattr(model, "ckpt_path", "yolo26n.pt"))
        if downloaded.is_file() and downloaded.resolve() != model_path.resolve():
            downloaded.replace(model_path)

    start = perf_counter()
    results = model.predict(source=str(image_path), device="cpu", verbose=False)
    elapsed_ms = round((perf_counter() - start) * 1000, 2)
    result = results[0]
    names = result.names
    detections = []
    for box in result.boxes:
        class_id = int(box.cls[0])
        detections.append(
            {
                "class_id": class_id,
                "class_name": str(names[class_id]),
                "confidence": round(float(box.conf[0]), 6),
                "bbox": [round(float(value), 2) for value in box.xyxy[0].tolist()],
            }
        )

    annotated_path = output_dir / f"{image_path.stem}_yolo26.png"
    result.save(filename=str(annotated_path))
    with Image.open(image_path) as image:
        width, height = image.size
    payload = {
        "model_family": "Ultralytics YOLO",
        "model_variant": "YOLO26n",
        "weights": str(model_path),
        "device": "cpu",
        "image": str(image_path),
        "image_dimensions": {"width": width, "height": height},
        "processing_time_ms": elapsed_ms,
        "detection_count": len(detections),
        "detections": detections,
        "annotated_image": str(annotated_path),
    }
    (output_dir / "yolo26-result.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    print(json.dumps(run(args.image.resolve(), args.model.resolve(), args.output_dir.resolve()), indent=2))


if __name__ == "__main__":
    main()
