"""Test whether combining both engines would beat the better single engine.

Usage:  python -m evaluation.fusion DATA_FOLDER --open-test "reason"

This is research for Phase 5. It writes a report and never changes the
application. Without about 100 paired cases per disease it refuses to run.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from app.services.image_classifier import CLASS_NAMES
from evaluation.calibrate import fit_logistic
from evaluation.dataset import Case, DatasetError, cases_in_split, load_cases
from evaluation.evaluate import log_test_opening
from evaluation.metrics import group_interval, mcnemar
from evaluation.systems import (
    Measured,
    active_diseases,
    class_answer,
    measure_cases,
    rule_ranking,
)


PAIRED_CASES_PER_DISEASE = 100
RIDGE = 1.0


def check_paired(cases: list[Case], diseases: list[str]) -> None:
    """Refuse until every disease has enough photo, symptom and expert cases."""
    counts = Counter(case.label for case in cases if case.symptoms)
    short = [
        f"{name} {counts[name]}" for name in diseases
        if counts[name] < PAIRED_CASES_PER_DISEASE
    ]
    if short:
        raise DatasetError(
            f"Fusion needs {PAIRED_CASES_PER_DISEASE} paired cases per disease. "
            f"Too few: {', '.join(short)}."
        )


def _features(item: Measured, disease: str) -> list[float]:
    photo = max(
        (
            score for name, score in zip(CLASS_NAMES, item.prediction.probabilities)
            if class_answer(name) == disease
        ),
        default=0.0,
    )
    rule = next(
        (entry.match_score for entry in item.rules.candidates if entry.slug == disease), 0.0
    )
    # Two separate terms and one shared term: the scores are never averaged.
    return [float(np.log(max(photo, 1e-6))), rule, photo * rule]


def _photo_choice(item: Measured, diseases: list[str]) -> str:
    return max(diseases, key=lambda name: _features(item, name)[0])


def compare(  # pylint: disable=too-many-locals
    fitting: list[Measured], testing: list[Measured], groups: list[str],
    diseases: dict[str, list[str]],
) -> dict:
    """Fit on validation cases and compare all systems on the test cases."""
    rows, target = [], []
    for item in fitting:
        for name in diseases[item.case.crop]:
            rows.append(_features(item, name))
            target.append(float(item.case.label == name))
    data = np.array(rows)
    middle, spread = data.mean(axis=0), data.std(axis=0) + 1e-9
    weights, bias = fit_logistic((data - middle) / spread, np.array(target), RIDGE)

    def fused(item: Measured) -> str:
        names = diseases[item.case.crop]
        scores = [
            float(((np.array(_features(item, name)) - middle) / spread) @ weights + bias)
            for name in names
        ]
        return names[int(np.argmax(scores))]

    truth = [item.case.label for item in testing]
    right = {
        "photo": [_photo_choice(item, diseases[item.case.crop]) == real
                  for item, real in zip(testing, truth)],
        "rules": [(rule_ranking(item) or [None])[0] == real
                  for item, real in zip(testing, truth)],
        "fusion": [fused(item) == real for item, real in zip(testing, truth)],
    }
    better = max(("photo", "rules"), key=lambda name: sum(right[name]))
    gain = [float(new) - float(old) for new, old in zip(right["fusion"], right[better])]
    interval = group_interval(gain, groups)
    return {
        "test_cases": len(testing),
        "accuracy": {name: float(np.mean(values)) for name, values in right.items()},
        "better_single_engine": better,
        "gain": float(np.mean(gain)),
        "gain_interval": interval,
        "comparison": mcnemar(right["fusion"], right[better]),
        "fusion_justified": bool(interval and interval[0] > 0),
    }


def main() -> None:
    """Write fusion-report.json and state whether fusion is justified."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--open-test", metavar="REASON", required=True)
    parser.add_argument("--database", type=Path)
    args = parser.parse_args()
    try:
        everything = load_cases(args.folder)
        crops = sorted({case.crop for case in everything})
        diseases = {crop: active_diseases(args.database, crop) for crop in crops}
        check_paired(everything, [name for names in diseases.values() for name in names])
        chosen = {}
        for split in ("validation", "test"):
            cases, groups = cases_in_split(args.folder, split)
            kept = [
                (case, group) for case, group in zip(cases, groups)
                if case.symptoms and case.label in diseases[case.crop]
            ]
            if not kept:
                raise DatasetError(f"The {split} split has no paired disease cases.")
            chosen[split] = (
                list(measure_cases([case for case, _group in kept], args.database)),
                [group for _case, group in kept],
            )
        log_test_opening(args.folder, args.open_test)
        report = compare(
            chosen["validation"][0], chosen["test"][0], chosen["test"][1], diseases
        )
    except DatasetError as error:
        raise SystemExit(str(error)) from error
    (args.folder / "fusion-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    print("Fusion is justified." if report["fusion_justified"] else
          "Fusion is not justified. Keep the decision table.")


if __name__ == "__main__":
    main()
