from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app.services import construction_comparator


def _save_image(path: Path, size=(100, 100), color="blue", rectangle=None):
    image = Image.new("RGB", size, color)
    if rectangle:
        ImageDraw.Draw(image).rectangle(rectangle, fill="red")
    image.save(path)


def _compare(tmp_path, before_size=(100, 100), after_size=(100, 100), rectangle=None):
    before = tmp_path / "before.png"
    after = tmp_path / "after.png"
    output = tmp_path / "overlay.png"
    _save_image(before, before_size)
    _save_image(after, after_size, rectangle=rectangle)
    return construction_comparator.compare_images(before, after, output), output


@pytest.mark.skipif(construction_comparator.cv2 is None, reason="OpenCV is not installed in this backend environment")
def test_opencv_identical_localized_major_and_resized_comparisons(tmp_path):
    # Use separate directories because each case writes the same filenames.
    for name in ("identical", "localized", "major", "resized"):
        (tmp_path / name).mkdir()

    identical, output = _compare(tmp_path / "identical")
    assert identical["analysis_engine"] == "OpenCV absolute pixel difference"
    assert identical["changed_pixel_ratio"] == 0
    assert identical["alignment_warning"] is None
    assert output.exists()

    localized, output = _compare(tmp_path / "localized", rectangle=(40, 40, 49, 49))
    assert 0 < localized["changed_pixel_ratio"] < 0.35
    assert localized["changed_area_bbox"] == [40, 40, 50, 50]
    assert localized["alignment_warning"] is None
    assert output.exists()

    before = tmp_path / "major" / "before.png"
    after = tmp_path / "major" / "after.png"
    output = tmp_path / "major" / "overlay.png"
    _save_image(before, color="blue")
    _save_image(after, color="red")
    major = construction_comparator.compare_images(before, after, output)
    assert major["changed_pixel_ratio"] > 0.99
    assert major["alignment_warning"]
    assert output.exists()

    resized, output = _compare(tmp_path / "resized", after_size=(80, 120))
    assert resized["resized_after_image"] is True
    assert resized["resolution"] == "100x100"
    assert output.exists()


def test_pillow_fallback_keeps_separate_engine_and_overlay(tmp_path, monkeypatch):
    monkeypatch.setattr(construction_comparator, "cv2", None)
    result, output = _compare(tmp_path, rectangle=(40, 40, 49, 49))
    assert result["analysis_engine"] == "Pillow absolute pixel difference fallback (OpenCV unavailable)"
    assert result["analysis_engine"] != "OpenCV absolute pixel difference"
    assert result["changed_area_bbox"] == [40, 40, 50, 50]
    assert result["visualization_type"] == "difference overlay on normalized before image"
    assert output.exists()
