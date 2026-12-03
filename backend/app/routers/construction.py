"""Amaravati construction progress tracking endpoints."""

from datetime import date
import json
from pathlib import Path
import shutil
import uuid

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from PIL import Image, UnidentifiedImageError

from ..database import db_session
from .. import config as app_config
from ..config import MAX_IMAGE_UPLOAD_BYTES, ensure_directories
from ..schemas import ConstructionSiteUpdate
from ..services.construction_comparator import compare_images


router = APIRouter(prefix="/construction", tags=["Construction"])


@router.get("")
def list_construction_sites(zone_id: str | None = Query(default=None)) -> list[dict]:
    """List Amaravati infrastructure construction sites and progress metrics."""
    query = "SELECT * FROM construction_sites WHERE 1=1"
    params: list[str] = []
    if zone_id:
        query += " AND zone_id = ?"
        params.append(zone_id)
    query += " ORDER BY site_code ASC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["variance_pct"] = round(item["actual_pct"] - item["planned_pct"], 1)
        result.append(item)
    return result


@router.patch("/{site_code}")
def update_construction_site(site_code: str, payload: ConstructionSiteUpdate) -> dict:
    """Update actual completion percentage and aerial survey notes for a site."""
    survey_date = payload.last_survey_date or date.today().isoformat()
    with db_session() as conn:
        cur = conn.execute(
            """
            UPDATE construction_sites
            SET actual_pct = ?, status = ?, notes = ?, last_survey_date = ?
            WHERE site_code = ?
            """,
            (
                payload.actual_pct,
                payload.status,
                payload.notes,
                survey_date,
                site_code.upper(),
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Construction site not found.")
        row = conn.execute(
            "SELECT * FROM construction_sites WHERE site_code = ?",
            (site_code.upper(),),
        ).fetchone()
    item = dict(row)
    item["variance_pct"] = round(item["actual_pct"] - item["planned_pct"], 1)
    return item


@router.delete("/{site_code}", status_code=204)
def delete_construction_site(site_code: str) -> None:
    """Delete a site and its comparison history/media as one operation."""
    normalized = site_code.upper()
    with db_session() as conn:
        site = conn.execute("SELECT site_code FROM construction_sites WHERE site_code = ?", (normalized,)).fetchone()
        if not site:
            raise HTTPException(status_code=404, detail="Construction site not found.")
        rows = conn.execute("SELECT before_image_filename, after_image_filename, diff_image_filename FROM construction_comparisons WHERE site_code = ?", (normalized,)).fetchall()
        conn.execute("DELETE FROM construction_comparisons WHERE site_code = ?", (normalized,))
        conn.execute("DELETE FROM construction_sites WHERE site_code = ?", (normalized,))
    media_dir = app_config.UPLOAD_DIR / "construction"
    for row in rows:
        for filename in row:
            (media_dir / filename).unlink(missing_ok=True)


ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def _serialize_comparison(row) -> dict:
    item = dict(row)
    item["metrics"] = json.loads(item.pop("metrics_json", "{}"))
    item["before_image_url"] = f"/media/construction/{item.pop('before_image_filename')}"
    item["after_image_url"] = f"/media/construction/{item.pop('after_image_filename')}"
    item["diff_image_url"] = f"/media/construction/{item.pop('diff_image_filename')}"
    return item


@router.get("/{site_code}/comparisons")
def list_comparisons(site_code: str) -> list[dict]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM construction_comparisons WHERE site_code = ? ORDER BY id DESC", (site_code.upper(),)).fetchall()
    return [_serialize_comparison(row) for row in rows]


@router.post("/{site_code}/compare", status_code=201)
async def compare_construction_images(
    site_code: str,
    before_file: UploadFile = File(...),
    after_file: UploadFile = File(...),
    before_date: str = Form(...),
    after_date: str = Form(...),
) -> dict:
    ensure_directories()
    with db_session() as conn:
        site = conn.execute("SELECT site_code FROM construction_sites WHERE site_code = ?", (site_code.upper(),)).fetchone()
    if not site:
        raise HTTPException(status_code=404, detail="Construction site not found.")

    temp_paths = []
    saved_paths = []
    try:
        for upload in (before_file, after_file):
            ext = Path(upload.filename or "capture.png").suffix.lower()
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                raise HTTPException(status_code=400, detail="Unsupported construction image format.")
            content = await upload.read()
            if not content or len(content) > MAX_IMAGE_UPLOAD_BYTES:
                raise HTTPException(status_code=400, detail="Construction image is empty or exceeds the upload limit.")
            temp_path = app_config.UPLOAD_DIR / f"tmp_compare_{uuid.uuid4().hex[:10]}{ext}"
            temp_path.write_bytes(content)
            temp_paths.append(temp_path)
            try:
                with Image.open(temp_path) as image:
                    image.verify()
            except (UnidentifiedImageError, OSError) as exc:
                raise HTTPException(status_code=400, detail="Construction upload is not a valid readable image.") from exc

        uid = uuid.uuid4().hex[:10]
        output_dir = app_config.UPLOAD_DIR / "construction"
        output_dir.mkdir(parents=True, exist_ok=True)
        before_name = f"before_{uid}{Path(before_file.filename or '.png').suffix.lower()}"
        after_name = f"after_{uid}{Path(after_file.filename or '.png').suffix.lower()}"
        diff_name = f"diff_{uid}.png"
        for source, name in zip(temp_paths, (before_name, after_name)):
            target = output_dir / name
            shutil.copyfile(source, target)
            saved_paths.append(target)
        metrics = compare_images(output_dir / before_name, output_dir / after_name, output_dir / diff_name)
        saved_paths.append(output_dir / diff_name)
        with db_session() as conn:
            count = conn.execute("SELECT COUNT(*) AS cnt FROM construction_comparisons").fetchone()["cnt"]
            code = f"CMP-2026-{501 + int(count)}"
            conn.execute(
                """INSERT INTO construction_comparisons (
                    comparison_code, site_code, before_date, after_date,
                    before_image_filename, after_image_filename, diff_image_filename,
                    analysis_engine, metrics_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (code, site_code.upper(), before_date, after_date, before_name, after_name, diff_name, metrics["analysis_engine"], json.dumps(metrics)),
            )
            row = conn.execute("SELECT * FROM construction_comparisons WHERE comparison_code = ?", (code,)).fetchone()
        return _serialize_comparison(row)
    finally:
        for path in temp_paths:
            path.unlink(missing_ok=True)
