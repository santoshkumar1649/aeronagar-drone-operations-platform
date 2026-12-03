from pathlib import Path

from PIL import Image

from app.services import ai_inspector


def _image(path: Path):
    Image.new("RGB", (64, 48), "gray").save(path)


def test_damage_mode_is_unavailable_without_specialized_weights(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    annotated = tmp_path / "annotated.png"
    _image(image)
    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_PATH", "")
    monkeypatch.setattr(ai_inspector, "_analyze_with_yolo", lambda *_args: (_ for _ in ()).throw(AssertionError("general YOLO must not run")))

    result = ai_inspector.analyze_aerial_image(image, annotated, inspection_mode="INFRASTRUCTURE_DAMAGE")

    assert result["defect_type"] == "DAMAGE_MODEL_UNAVAILABLE"
    assert result["metrics"]["result_state"] == "DAMAGE_MODEL_UNAVAILABLE"
    assert result["metrics"]["damage_model_status"] == "MODEL NOT CONFIGURED"
    assert result["detections"] == []
    assert "undamaged" not in result["summary"].lower()
    assert annotated.exists()


def test_damage_mode_reports_missing_configured_weights(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    annotated = tmp_path / "annotated.png"
    _image(image)
    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_PATH", str(tmp_path / "missing_damage.pt"))

    result = ai_inspector.analyze_aerial_image(image, annotated, inspection_mode="INFRASTRUCTURE_DAMAGE")

    assert result["defect_type"] == "DAMAGE_MODEL_UNAVAILABLE"
    assert result["metrics"]["damage_model_status"] == "MODEL WEIGHTS MISSING"
    assert result["detections"] == []


def test_damage_model_reports_only_its_supported_classes(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    annotated = tmp_path / "annotated.png"
    weights = tmp_path / "damage.pt"
    _image(image)
    weights.write_bytes(b"test checkpoint placeholder")

    class Value:
        def __init__(self, value):
            self.value = value

        def __getitem__(self, index):
            return self.value[index]

        def tolist(self):
            return self.value

    class Matrix(Value):
        def __getitem__(self, index):
            return Matrix(self.value[index])

    class Box:
        def __init__(self, class_id, confidence, bbox):
            self.cls = Value([class_id])
            self.conf = Value([confidence])
            self.xyxy = Matrix([bbox])

    class Result:
        names = {0: "road_crack", 1: "person"}
        boxes = [Box(0, 0.91, [1, 2, 30, 40]), Box(1, 0.99, [5, 6, 20, 25])]

        def save(self, filename):
            Image.open(image).save(filename)

    class FakeModel:
        def predict(self, **_kwargs):
            return [Result()]

    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_PATH", str(weights))
    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_VARIANT", "test-damage")
    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_CLASSES", ("road_crack",))
    monkeypatch.setattr(ai_inspector, "YOLO", lambda _path: FakeModel())
    monkeypatch.setattr(ai_inspector, "_DAMAGE_MODEL", None)
    monkeypatch.setattr(ai_inspector, "_DAMAGE_MODEL_KEY", None)
    monkeypatch.setattr(ai_inspector, "_DAMAGE_INIT_ERROR", None)

    result = ai_inspector.analyze_aerial_image(image, annotated, inspection_mode="INFRASTRUCTURE_DAMAGE")

    assert result["defect_type"] == "DAMAGE_CANDIDATES_FOUND"
    assert [item["class_name"] for item in result["detections"]] == ["road_crack"]
    assert result["metrics"]["supported_classes"] == ["person", "road_crack"]
    assert result["metrics"]["detection_engine"] == "Specialized infrastructure damage model"
    assert result["metrics"]["result_state"] == "DAMAGE_CANDIDATES_FOUND"
    assert annotated.exists()


def test_no_damage_candidates_are_not_a_safety_conclusion(tmp_path, monkeypatch):
    image = tmp_path / "capture.png"
    annotated = tmp_path / "annotated.png"
    weights = tmp_path / "damage.pt"
    _image(image)
    weights.write_bytes(b"test checkpoint placeholder")

    class EmptyResult:
        names = {0: "road_crack"}
        boxes = []

        def save(self, filename):
            Image.open(image).save(filename)

    class EmptyModel:
        def predict(self, **_kwargs):
            return [EmptyResult()]

    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_PATH", str(weights))
    monkeypatch.setattr(ai_inspector, "DAMAGE_MODEL_CLASSES", ("road_crack",))
    monkeypatch.setattr(ai_inspector, "YOLO", lambda _path: EmptyModel())
    monkeypatch.setattr(ai_inspector, "_DAMAGE_MODEL", None)
    monkeypatch.setattr(ai_inspector, "_DAMAGE_MODEL_KEY", None)
    monkeypatch.setattr(ai_inspector, "_DAMAGE_INIT_ERROR", None)

    result = ai_inspector.analyze_aerial_image(image, annotated, inspection_mode="INFRASTRUCTURE_DAMAGE")

    assert result["defect_type"] == "NO_DAMAGE_CANDIDATES_DETECTED"
    assert result["confidence"] == 0.0
    assert "does not confirm" in result["summary"]
    assert result["metrics"]["result_state"] == "NO_DAMAGE_CANDIDATES_DETECTED"
