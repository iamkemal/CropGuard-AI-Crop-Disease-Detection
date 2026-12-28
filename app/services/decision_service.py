"""Store and read the combined photo and symptom decision for one diagnosis."""

from __future__ import annotations

import json
import sqlite3

from app.services.decision_engine import (
    Decision,
    assess_photo,
    assess_symptoms,
    decide,
    symptoms_to_check,
    unexplained_symptoms,
)
from app.services.image_classifier import CLASS_TO_DISEASE_SLUG, ImagePrediction
from app.services.image_quality import ImageQuality
from app.services.inference_engine import InferenceResult


def recognizable_diseases(
    connection: sqlite3.Connection, crop_slug: str
) -> frozenset[str]:
    """Name the active diseases of one crop that the photo model has learned."""
    active = {
        str(row[0])
        for row in connection.execute(
            """
            SELECT d.slug FROM diseases AS d JOIN crops AS c ON c.id = d.crop_id
            WHERE c.slug = ? AND d.is_active = 1
            """,
            (crop_slug,),
        )
    }
    return frozenset(active & set(CLASS_TO_DISEASE_SLUG.values()))


def _disease_signs(
    connection: sqlite3.Connection, slugs: set[str]
) -> dict[str, tuple[str, ...]]:
    """List the active signs linked to each disease, key signs first."""
    signs: dict[str, tuple[str, ...]] = {}
    for slug in slugs:
        rows = connection.execute(
            """
            SELECT s.slug FROM disease_symptoms AS ds
            JOIN diseases AS d ON d.id = ds.disease_id
            JOIN symptoms AS s ON s.id = ds.symptom_id
            WHERE d.slug = ? AND s.is_active = 1
            ORDER BY ds.is_key DESC, ds.weight DESC, s.label COLLATE NOCASE
            """,
            (slug,),
        )
        signs[slug] = tuple(str(row[0]) for row in rows)
    return signs


def make_decision(
    connection: sqlite3.Connection,
    result: InferenceResult,
    prediction: ImagePrediction | None,
    quality: ImageQuality | None,
    calibration=None,
) -> Decision:
    """Reduce both results to evidence states and look up the outcome."""
    return decide(
        assess_photo(prediction, quality, calibration),
        assess_symptoms(result),
        recognizable_diseases(connection, result.crop_slug),
    )


def _decision_details(
    connection: sqlite3.Connection, decision: Decision, result: InferenceResult
) -> dict[str, list[str]]:
    """Keep what the page needs, so later rule edits cannot change old results."""
    photo_disease = decision.photo.disease_slug
    named = list(decision.symptoms.diseases)
    involved = set(named) | ({photo_disease} if photo_disease else set())
    signs = _disease_signs(connection, involved)
    selected = [item.slug for item in result.selected_symptoms]
    check: list[str] = []
    if decision.outcome in {"conflict", "photo_supported", "inconclusive"}:
        for slug in dict.fromkeys(filter(None, (photo_disease, *named))):
            check.extend(symptoms_to_check(slug, involved, signs, selected)[:2])
    return {
        "photo_disease": [photo_disease] if photo_disease else [],
        "symptom_diseases": named,
        "check": list(dict.fromkeys(check))[:4],
        "unexplained": list(
            unexplained_symptoms(result, named[0] if named else None)
        ),
    }


# Each argument is one separate record to store.
def save_decision(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    connection: sqlite3.Connection,
    diagnosis_id: int,
    result: InferenceResult,
    decision: Decision,
    prediction: ImagePrediction | None,
    quality: ImageQuality | None,
) -> None:
    """Store the decision, the leading model scores and the photo measurements."""
    try:
        connection.execute(
            """
            INSERT INTO diagnosis_decisions
                (diagnosis_id, outcome, photo_state, symptom_state, reasons,
                 disease_slug, details, policy_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                diagnosis_id,
                decision.outcome,
                decision.photo.state,
                decision.symptoms.state,
                json.dumps(decision.reasons),
                decision.disease_slug,
                json.dumps(_decision_details(connection, decision, result)),
                decision.policy_version,
            ),
        )
        if prediction is not None:
            connection.executemany(
                """
                INSERT INTO diagnosis_image_scores
                    (diagnosis_id, rank, class_label, score_percent)
                VALUES (?, ?, ?, ?)
                """,
                (
                    (diagnosis_id, rank, label, score)
                    for rank, (label, score) in enumerate(prediction.top_scores, 1)
                ),
            )
        if quality is not None:
            connection.execute(
                """
                INSERT INTO diagnosis_image_quality
                    (diagnosis_id, width, height, brightness, contrast, sharpness,
                     warnings, view_agreement)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    diagnosis_id,
                    quality.width,
                    quality.height,
                    quality.brightness,
                    quality.contrast,
                    quality.sharpness,
                    json.dumps(quality.warnings),
                    prediction.view_agreement if prediction else None,
                ),
            )
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise


def _named(connection: sqlite3.Connection, table: str, column: str, slugs) -> list[dict]:
    """Look up current display names, skipping records that no longer exist."""
    found = []
    for slug in slugs:
        row = connection.execute(
            f"SELECT slug, {column} AS name, is_active FROM {table} WHERE slug = ?",
            (slug,),
        ).fetchone()
        if row is not None:
            found.append(dict(row))
    return found


def load_decision(connection: sqlite3.Connection, diagnosis_id: int) -> dict | None:
    """Read a stored decision. Diagnoses made before this feature have none."""
    row = connection.execute(
        "SELECT * FROM diagnosis_decisions WHERE diagnosis_id = ?",
        (diagnosis_id,),
    ).fetchone()
    if row is None:
        return None
    details = json.loads(row["details"])
    quality = connection.execute(
        "SELECT * FROM diagnosis_image_quality WHERE diagnosis_id = ?",
        (diagnosis_id,),
    ).fetchone()
    return {
        "outcome": row["outcome"],
        "photo_state": row["photo_state"],
        "symptom_state": row["symptom_state"],
        "reasons": json.loads(row["reasons"]),
        "policy_version": row["policy_version"],
        "disease": next(
            iter(_named(connection, "diseases", "name", filter(None, [row["disease_slug"]]))),
            None,
        ),
        "photo_disease": _named(connection, "diseases", "name", details["photo_disease"]),
        "symptom_diseases": _named(
            connection, "diseases", "name", details["symptom_diseases"]
        ),
        "check": _named(connection, "symptoms", "label", details["check"]),
        "unexplained": _named(connection, "symptoms", "label", details["unexplained"]),
        "quality": dict(quality) if quality is not None else None,
        "warnings": json.loads(quality["warnings"]) if quality is not None else [],
        "scores": connection.execute(
            """
            SELECT rank, class_label, score_percent FROM diagnosis_image_scores
            WHERE diagnosis_id = ? ORDER BY rank
            """,
            (diagnosis_id,),
        ).fetchall(),
    }
