"""Export permitted field cases for evaluation without personal details."""

from __future__ import annotations

import csv
import hashlib
import shutil
import sqlite3
from pathlib import Path

from app.services.review_service import consented_cases


MANIFEST_FIELDS = (
    "case_id", "photo", "sha256", "crop", "label", "symptoms",
    "farmer_code", "farm_code", "device", "month", "reviews", "methods",
)


class FieldExportError(ValueError):
    """Raised when an export could overwrite or mix with other data."""


def export_field_cases(
    connection: sqlite3.Connection, upload_folder: Path, target: Path
) -> dict[str, int]:
    """Copy settled cases and write manifest.csv. Names and exact dates stay out."""
    if target.exists() and any(target.iterdir()):
        raise FieldExportError("Choose a new or empty folder for the export.")
    photos = target / "photos"
    photos.mkdir(parents=True, exist_ok=True)
    summary = {"exported": 0, "open": 0, "missing": 0}
    with (target / "manifest.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, MANIFEST_FIELDS)
        writer.writeheader()
        for case in consented_cases(connection):
            if case["label"] is None:
                summary["open"] += 1
                continue
            source = upload_folder / Path(case["image_path"]).name
            if not source.is_file():
                summary["missing"] += 1
                continue
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            # The same case keeps its number in every export, so splits stay sealed.
            # The random farmer code prevents tracing it back to a record number.
            secret = f"{case['farmer_code']}:{case['id']}:{digest}"
            case_id = f"case-{hashlib.sha256(secret.encode()).hexdigest()[:16]}"
            name = f"{case_id}{source.suffix.lower()}"
            shutil.copyfile(source, photos / name)
            symptoms = connection.execute(
                """
                SELECT s.slug FROM diagnosis_symptoms AS ds
                JOIN symptoms AS s ON s.id = ds.symptom_id
                WHERE ds.diagnosis_id = ? ORDER BY s.slug
                """,
                (case["id"],),
            ).fetchall()
            writer.writerow({
                "case_id": case_id,
                "photo": f"photos/{name}",
                "sha256": digest,
                "crop": case["crop_slug"],
                "label": case["label"],
                "symptoms": "|".join(row[0] for row in symptoms),
                "farmer_code": case["farmer_code"],
                "farm_code": case["farm_code"],
                "device": case["device"],
                "month": case["created_at"][:7],
                "reviews": len(case["reviews"]),
                "methods": "|".join(sorted({row["method"] for row in case["reviews"]})),
            })
            summary["exported"] += 1
    return summary
