"""Image-to-image construction comparison without inferring completion percentage."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

try:
    import cv2
except ImportError:
    cv2 = None

PIXEL_CHANGE_THRESHOLD = 24
SUBSTANTIAL_CHANGE_RATIO = 0.35


def _alignment_warning(changed_ratio: float, resized_after: bool, before_size: tuple[int, int], after_size: tuple[int, int]) -> str | None:
    """Warn when pixel change may be caused by capture alignment."""
    if changed_ratio >= SUBSTANTIAL_CHANGE_RATIO:
        return (
            "Images differ substantially. Review camera position, framing, lighting, and viewpoint "
            "before attributing the change to the site."
        )
    if resized_after:
        before_ratio = before_size[0] / before_size[1]
        after_ratio = after_size[0] / after_size[1]
        if abs(before_ratio - after_ratio) / max(before_ratio, after_ratio) > 0.05:
            return "Image dimensions or aspect ratios differ substantially; pixel alignment is uncertain."
    return None


def _metrics(*, engine: str, changed_pixels: int, total_pixels: int, mean_difference: float, bbox: list[int] | None,
             resolution: str, resized_after: bool, warning: str | None, changed_regions: int) -> dict:
    return {
        "analysis_engine": engine,
        "changed_pixel_ratio": round(changed_pixels / total_pixels, 6),
        "mean_absolute_difference": round(mean_difference, 4),
        "changed_area_bbox": bbox,
        "changed_region_count": changed_regions,
        "resolution": resolution,
        "resized_after_image": resized_after,
        "visualization_type": "difference overlay on normalized before image",
        "alignment_warning": warning,
    }


def compare_images(before_path: Path, after_path: Path, diff_path: Path) -> dict:
    """Compare normalized images and save an informative changed-region overlay."""
    if cv2 is not None:
        before = cv2.imread(str(before_path), cv2.IMREAD_COLOR)
        after = cv2.imread(str(after_path), cv2.IMREAD_COLOR)
        if before is None or after is None:
            raise ValueError("One or both images could not be decoded by OpenCV.")
        before_size = (before.shape[1], before.shape[0])
        after_size = (after.shape[1], after.shape[0])
        resized_after = before.shape[:2] != after.shape[:2]
        if before.shape[:2] != after.shape[:2]:
            after = cv2.resize(after, before_size, interpolation=cv2.INTER_AREA)
        difference = cv2.absdiff(before, after)
        gray = cv2.cvtColor(difference, cv2.COLOR_BGR2GRAY)
        threshold = cv2.threshold(gray, PIXEL_CHANGE_THRESHOLD, 255, cv2.THRESH_BINARY)[1]
        changed_pixels = int(cv2.countNonZero(threshold))
        total_pixels = int(threshold.shape[0] * threshold.shape[1])
        mean_difference = float(difference.mean())
        coordinates = cv2.findNonZero(threshold)
        bbox = None
        if coordinates is not None:
            x, y, width, height = cv2.boundingRect(coordinates)
            bbox = [x, y, x + width, y + height]
        contours, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        # Tint only changed regions while preserving the normalized before image.
        overlay = before.copy()
        overlay[threshold > 0] = (0, 0, 255)
        diff_image = cv2.addWeighted(before, 0.55, overlay, 0.45, 0)
        if bbox:
            cv2.rectangle(diff_image, (bbox[0], bbox[1]), (bbox[2] - 1, bbox[3] - 1), (0, 215, 255), 2)
        diff_path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(diff_path), diff_image):
            raise ValueError("The comparison overlay could not be written.")
        ratio = changed_pixels / total_pixels
        return _metrics(engine="OpenCV absolute pixel difference", changed_pixels=changed_pixels, total_pixels=total_pixels,
                        mean_difference=mean_difference, bbox=bbox, changed_regions=len(contours),
                        resolution=f"{before.shape[1]}x{before.shape[0]}", resized_after=resized_after,
                        warning=_alignment_warning(ratio, resized_after, before_size, after_size))

    with Image.open(before_path) as before_image, Image.open(after_path) as after_image:
        before = ImageOps.exif_transpose(before_image).convert("RGB")
        after = ImageOps.exif_transpose(after_image).convert("RGB")
        after_size = after.size
        resized_after = before.size != after.size
        if resized_after:
            after = after.resize(before.size)
        difference = ImageChops.difference(before, after)
        gray = ImageOps.grayscale(difference)
        threshold = gray.point(lambda value: 255 if value > PIXEL_CHANGE_THRESHOLD else 0)
        histogram = threshold.histogram()
        changed_pixels = histogram[255]
        total_pixels = before.width * before.height
        mean_difference = sum(value * count for value, count in enumerate(gray.histogram())) / total_pixels
        bbox = threshold.getbbox()
        highlight = Image.new("RGB", before.size, (235, 40, 40))
        diff_image = Image.composite(highlight, before, threshold)
        diff_image = Image.blend(before, diff_image, 0.55)
        if bbox:
            ImageDraw.Draw(diff_image).rectangle(bbox, outline=(255, 190, 0), width=2)
        diff_path.parent.mkdir(parents=True, exist_ok=True)
        diff_image.save(diff_path, format="PNG")
        ratio = changed_pixels / total_pixels
        return _metrics(engine="Pillow absolute pixel difference fallback (OpenCV unavailable)", changed_pixels=changed_pixels,
                        total_pixels=total_pixels, mean_difference=mean_difference, bbox=list(bbox) if bbox else None,
                        changed_regions=1 if bbox else 0, resolution=f"{before.width}x{before.height}",
                        resized_after=resized_after, warning=_alignment_warning(ratio, resized_after, before.size, after_size))
