# Infrastructure Damage Inspection Model

AeroNagar has two separate inspection modes:

- **General Object Detection** uses the configured `yolo26n.pt` model and reports only the object classes returned by that model.
- **Infrastructure Damage Inspection** requires a separately trained Ultralytics object-detection model. It does not fall back to YOLO26 or the Pillow heuristic detector.

Until `AERONAGAR_DAMAGE_MODEL` points to an available weight file, the damage mode returns `DAMAGE_MODEL_UNAVAILABLE`. A no-detection result is `NO_DAMAGE_CANDIDATES_DETECTED`; it is not evidence that infrastructure is undamaged or safe.

## Model and configuration

The specialized model must be an Ultralytics-compatible object-detection checkpoint, normally a `.pt` file exported from a supported YOLO detection architecture. Keep the weights outside Git, for example:

```powershell
$env:AERONAGAR_DAMAGE_MODEL = "C:\AeroNagar\models\aeronagar_damage.pt"
$env:AERONAGAR_DAMAGE_MODEL_VARIANT = "AeroNagarDamage-v1"
$env:AERONAGAR_DAMAGE_MODEL_CLASSES = "road_crack,pothole,broken_pavement,damaged_shoulder,embankment_erosion,concrete_deterioration,exposed_reinforcement,culvert_damage"
```

Restart the FastAPI process after changing these variables. Verify `GET /api/v1/inspections/engine-status` reports `damage_inspection.status` as `READY` before using the mode.

Candidate class names for the first taxonomy are:

`road_crack`, `pothole`, `broken_pavement`, `damaged_shoulder`, `embankment_erosion`, `concrete_deterioration`, `exposed_reinforcement`, and `culvert_damage`.

The application reports a class only when it is returned by the configured damage model. The model's actual `names` map is returned as `supported_classes`; the list above is a proposed taxonomy, not an implemented detector.

## Dataset preparation

Use an Ultralytics YOLO detection dataset with one label text file per image. Each line is:

```text
class_id center_x center_y width height
```

Coordinates are normalized to `[0, 1]`, and `class_id` indexes the same ordered `names` list in the dataset YAML. Label only visible candidate regions; do not label “safe”, “undamaged”, or legal conclusions as damage classes. Keep capture conditions representative of drone imagery and include hard negatives such as intact roads, shadows, standing water, lane markings, construction materials, and ordinary surface texture.

Use separate, site-aware training and validation splits so near-duplicate frames from the same flight do not appear in both sets. Keep a held-out test set for final evaluation.

Track per-class precision, recall, mAP50, mAP50-95, confusion matrix, and false-positive rates on hard negatives. Review bounding-box quality and calibration at the operating confidence threshold. A model result remains a candidate for human review and does not certify structural safety.

## Training and installation outline

1. Create `data.yaml` with `path`, `train`, `val`, optional `test`, and ordered `names`.
2. Validate labels and image/label pairing before training.
3. Train and evaluate with a pinned Ultralytics version in the isolated backend environment.
4. Copy only the validated checkpoint to the local models directory outside Git.
5. Set `AERONAGAR_DAMAGE_MODEL`, `AERONAGAR_DAMAGE_MODEL_VARIANT`, and optionally `AERONAGAR_DAMAGE_MODEL_CLASSES`.
6. Check engine status, run representative positive and hard-negative images, and obtain qualified human review before operational use.
