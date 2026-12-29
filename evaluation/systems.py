"""Run the application's own photo model, Rule Engine and decision table."""

from __future__ import annotations

import sqlite3
import tempfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from app.database.seed import initialize_database
from app.services.decision_engine import NAMING_OUTCOMES, Decision
from app.services.decision_service import make_decision
from app.services.image_classifier import (
    CLASS_TO_DISEASE_SLUG,
    HEALTHY_CLASSES,
    ImagePrediction,
    predict_crop_image,
)
from app.services.image_quality import ImageQuality, measure_quality
from app.services.inference_engine import InferenceResult, infer_disease
from evaluation.dataset import Case, DatasetError


@dataclass(frozen=True)
class Measured:
    """Hold everything the application computed for one case."""
    case: Case
    prediction: ImagePrediction
    quality: ImageQuality
    rules: InferenceResult
    decision: Decision


def class_answer(class_label: str) -> str:
    """Translate a model class into the label language used by reviewers."""
    if class_label in HEALTHY_CLASSES:
        return "healthy"
    return CLASS_TO_DISEASE_SLUG.get(class_label, class_label)


def photo_ranking(item: Measured) -> list[str]:
    """Return the photo model's five highest answers."""
    return [class_answer(label) for label, _score in item.prediction.top_scores]


def photo_answer(item: Measured) -> str | None:
    """Return the photo answer only when its evidence is usable."""
    if item.decision.photo.state != "usable":
        return None
    return "healthy" if item.decision.photo.healthy else item.decision.photo.disease_slug


def rule_ranking(item: Measured) -> list[str]:
    """Return the Rule Engine's ranked diseases."""
    return [candidate.slug for candidate in item.rules.candidates]


def hybrid_answer(item: Measured) -> str | None:
    """Return the disease that the decision table names, if any."""
    if item.decision.outcome not in NAMING_OUTCOMES:
        return None
    return item.decision.disease_slug


def _open_database(path: Path | None, folder: str) -> sqlite3.Connection:
    if path is None:
        fresh = Path(folder) / "knowledge.sqlite3"
        initialize_database(fresh)
        path = fresh
    elif not path.is_file():
        raise DatasetError(f"Database not found: {path}")
    # Read-only, so an evaluation can never change the application's data.
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def active_diseases(database: Path | None, crop: str) -> list[str]:
    """List the diseases that the application offers for one crop."""
    with tempfile.TemporaryDirectory() as folder:
        with closing(_open_database(database, folder)) as connection:
            return [row[0] for row in connection.execute(
                """
                SELECT d.slug FROM diseases AS d JOIN crops AS c ON c.id = d.crop_id
                WHERE c.slug = ? AND d.is_active = 1 AND c.is_active = 1
                """,
                (crop,),
            )]


def measure_cases(
    cases: list[Case], database: Path | None = None, calibration=None
) -> Iterator[Measured]:
    """Run each case exactly as the farmer workflow would."""
    with tempfile.TemporaryDirectory() as folder:
        with closing(_open_database(database, folder)) as connection:
            for case in cases:
                prediction = predict_crop_image(
                    case.photo, case.crop, include_features=True
                )
                quality = measure_quality(case.photo)
                rules = infer_disease(connection, case.crop, case.symptoms)
                yield Measured(
                    case, prediction, quality, rules,
                    make_decision(connection, rules, prediction, quality, calibration),
                )
