"""Fit photo limits on the validation split. The result is not released.

Usage:  python -m evaluation.calibrate DATA_FOLDER

This writes calibration-candidate.json into the dataset folder. The application
ignores it until evaluation.release has tested it on the sealed test split.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from app.services.calibration import FORMAT_VERSION, file_sha256
from app.services.decision_engine import POLICY_VERSION
from app.services.image_classifier import CLASS_NAMES, MODEL_PATH
from evaluation.dataset import DatasetError, cases_in_split
from evaluation.metrics import wilson_interval
from evaluation.systems import Measured, class_answer, measure_cases


# Starting values to agree with an agronomist before any fitting.
MINIMUM_CASES = {"in_scope": 200, "per_label": 20, "not_a_plant": 100, "groups": 20}
TARGET_ACCURACY = 0.80
KEEP_PLANTS = 0.98
QUALITY_PERCENTILE = 1.0
RIDGE = 10.0
FOLDS = 5


def fit_temperature(probabilities: np.ndarray, truth: np.ndarray) -> float:
    """Find the single temperature with the lowest log loss."""
    logs = np.log(np.clip(probabilities, 1e-12, 1.0))
    rows = np.arange(len(truth))

    def loss(temperature: float) -> float:
        scaled = logs / temperature
        scaled -= scaled.max(axis=1, keepdims=True)
        norm = np.log(np.exp(scaled).sum(axis=1))
        return float((norm - scaled[rows, truth]).mean())

    grid = np.exp(np.linspace(np.log(0.25), np.log(20), 400))
    return float(min(grid, key=loss))


def scaled_confidence(probabilities: np.ndarray, temperature: float) -> np.ndarray:
    """Return the highest score of each photo after temperature scaling."""
    scaled = np.log(np.clip(probabilities, 1e-12, 1.0)) / temperature
    scaled = np.exp(scaled - scaled.max(axis=1, keepdims=True))
    return scaled.max(axis=1) / scaled.sum(axis=1)


def choose_confidence(confidence: np.ndarray, correct: np.ndarray) -> float | None:
    """Return the lowest limit whose lower accuracy bound reaches the target."""
    for limit in np.arange(0.5, 1.0, 0.01):
        kept = correct[confidence >= limit]
        if len(kept) >= 30:
            if wilson_interval(int(kept.sum()), len(kept))[0] >= TARGET_ACCURACY:
                return round(float(limit), 2)
    return None


def fit_logistic(
    features: np.ndarray, target: np.ndarray, ridge: float = RIDGE
) -> tuple[np.ndarray, float]:
    """Fit a regularized logistic model with equal weight for both groups."""
    data = np.hstack([features, np.ones((len(features), 1))])
    penalty = np.full(data.shape[1], ridge)
    penalty[-1] = 1e-6
    balance = np.where(target == 1, 0.5 / target.mean(), 0.5 / (1 - target.mean()))
    weights = np.zeros(data.shape[1])
    for _round in range(50):
        chance = 1 / (1 + np.exp(-np.clip(data @ weights, -30, 30)))
        gradient = data.T @ (balance * (chance - target)) + penalty * weights
        curve = data.T @ (data * (balance * chance * (1 - chance))[:, None])
        step = np.linalg.solve(curve + np.diag(penalty + 1e-9), gradient)
        weights -= step
        if np.abs(step).max() < 1e-6:
            break
    return weights[:-1], float(weights[-1])


def _chance(features: np.ndarray, weights: np.ndarray, bias: float) -> np.ndarray:
    return 1 / (1 + np.exp(-np.clip(features @ weights + bias, -50, 50)))


def fit_plant_gate(
    features: np.ndarray, is_plant: np.ndarray, groups: list[str]
) -> dict:
    """Fit the plant check and set its limit on farms left out of each fit."""
    order = {name: index % FOLDS for index, name in enumerate(sorted(set(groups)))}
    folds = np.array([order[name] for name in groups])
    held_out = np.zeros(len(features))
    target = is_plant.astype(float)
    for fold in range(FOLDS):
        outside = folds != fold
        if len(set(target[outside])) < 2:
            raise DatasetError("The plant check needs both kinds of photo in every fold.")
        weights, bias = fit_logistic(features[outside], target[outside])
        held_out[~outside] = _chance(features[~outside], weights, bias)
    limit = float(np.quantile(held_out[is_plant], 1 - KEEP_PLANTS))
    weights, bias = fit_logistic(features, target)
    return {
        "weights": [round(float(value), 6) for value in weights],
        "bias": bias,
        "minimum": limit,
        "validation_non_plants_accepted": float((held_out[~is_plant] >= limit).mean()),
    }


def check_enough(items: list[Measured], groups: list[str]) -> None:
    """Refuse to fit limits on too few or too narrow cases."""
    counts = Counter(item.case.label for item in items if item.case.should_answer)
    problems = []
    if sum(counts.values()) < MINIMUM_CASES["in_scope"]:
        problems.append(f"{sum(counts.values())} plant cases, need {MINIMUM_CASES['in_scope']}")
    problems += [
        f"{count} cases of {label}, need {MINIMUM_CASES['per_label']}"
        for label, count in sorted(counts.items()) if count < MINIMUM_CASES["per_label"]
    ]
    others = sum(1 for item in items if item.case.label == "not_a_plant")
    if others < MINIMUM_CASES["not_a_plant"]:
        problems.append(f"{others} non-plant photos, need {MINIMUM_CASES['not_a_plant']}")
    if len(set(groups)) < MINIMUM_CASES["groups"]:
        problems.append(f"{len(set(groups))} independent groups, need {MINIMUM_CASES['groups']}")
    if problems:
        raise DatasetError("Not enough field evidence to calibrate: " + "; ".join(problems))


def build_candidate(items: list[Measured], groups: list[str]) -> dict:
    """Fit every limit on validation cases only."""
    check_enough(items, groups)
    inside = [item for item in items if item.case.should_answer]
    known = {class_answer(name): index for index, name in enumerate(CLASS_NAMES)}
    learned = [item for item in inside if item.case.label in known]
    probabilities = np.array([item.prediction.probabilities for item in learned])
    truth = np.array([known[item.case.label] for item in learned])
    temperature = fit_temperature(probabilities, truth)
    everyone = np.array([item.prediction.probabilities for item in inside])
    confidence = scaled_confidence(everyone, temperature)
    correct = np.array([
        class_answer(item.prediction.class_label) == item.case.label for item in inside
    ])
    limit = choose_confidence(confidence, correct)
    if limit is None:
        raise DatasetError(
            "No confidence limit reaches the target accuracy on field photos. The "
            "current photo model is not reliable enough to calibrate. See Phase 5."
        )
    plants = [item.case.label != "not_a_plant" for item in items]
    sharpness = [item.quality.sharpness for item in inside]
    brightness = [item.quality.brightness for item in inside]
    return {
        "format_version": FORMAT_VERSION,
        "released": False,
        "model_sha256": file_sha256(MODEL_PATH),
        "policy_version": POLICY_VERSION,
        "limits": {
            "temperature": temperature,
            "minimum_confidence": limit,
            "minimum_sharpness": float(np.percentile(sharpness, QUALITY_PERCENTILE)),
            "minimum_brightness": float(np.percentile(brightness, QUALITY_PERCENTILE)),
            "maximum_brightness": float(np.percentile(brightness, 100 - QUALITY_PERCENTILE)),
        },
        "plant_gate": fit_plant_gate(
            np.array([item.prediction.features for item in items]),
            np.array(plants), groups,
        ),
        "fitted_on": {"cases": len(items), "groups": len(set(groups))},
        "release_gates": {},
    }


def main() -> None:
    """Fit and store an unreleased candidate."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--database", type=Path)
    args = parser.parse_args()
    try:
        cases, groups = cases_in_split(args.folder, "validation")
        candidate = build_candidate(list(measure_cases(cases, args.database)), groups)
    except DatasetError as error:
        raise SystemExit(str(error)) from error
    path = args.folder / "calibration-candidate.json"
    path.write_text(json.dumps(candidate, indent=1), encoding="utf-8")
    print(f"Candidate written: {path}. It is not active. Next: evaluation.release")


if __name__ == "__main__":
    main()
