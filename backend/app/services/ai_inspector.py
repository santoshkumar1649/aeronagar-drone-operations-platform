"""AI-powered aerial imagery inspection & annotated defect detection service."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageStat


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
    """Analyze an aerial drone image, compute CV metrics, localize anomalies, and draw annotations."""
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
            "resolution": f"{width}x{height}",
            "edge_density": round(edge_density, 3),
            "edge_mean": round(edge_mean, 2),
            "contrast_stddev": round(contrast_std, 2),
            "dark_fissure_ratio": round(dark_ratio, 3),
            "moisture_ratio": round(moisture_ratio, 3),
            "thermal_hotspot_ratio": round(thermal_ratio, 3),
        },
    }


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
