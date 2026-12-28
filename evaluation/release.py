"""Test a calibration candidate on the sealed test split and apply the gates.

Usage:  python -m evaluation.release DATA_FOLDER

Only a candidate that passes every gate is written as calibration.json. Copy that
file to models/ to activate it. A failed candidate activates nothing.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.services.calibration import read_calibration
from evaluation.dataset import DatasetError, cases_in_split
from evaluation.evaluate import as_markdown, build_report, log_test_opening
from evaluation.metrics import wilson_interval
from evaluation.systems import (
    Measured,
    active_diseases,
    measure_cases,
    photo_answer,
)


# Proposed values. Agree them with an agronomist before the first test.
GATES = {
    "non_plants_accepted_at_most": 0.05,
    "diseased_called_healthy_at_most": 0.02,
    "agreement_accuracy_lower_bound": 0.80,
    "disease_recall_at_least": 0.60,
    "test_cases_per_disease": 30,
    "test_non_plants": 100,
}


def _gate(passed: bool, found: str, needed: str) -> dict:
    return {"passed": bool(passed), "found": found, "needed": needed}


def check_gates(  # pylint: disable=too-many-locals
    items: list[Measured], report: dict, diseases: set[str]
) -> dict[str, dict]:
    """Check every gate. Missing evidence is a failure, never a pass."""
    non_plants = [item for item in items if item.case.label == "not_a_plant"]
    accepted = sum(1 for item in non_plants if photo_answer(item) is not None)
    diseased = [
        item for item in items if item.case.should_answer and item.case.label != "healthy"
    ]
    healthy = sum(1 for item in diseased if photo_answer(item) == "healthy")
    classes = report["hybrid"]["classes"]
    support = {name: classes.get(name, {}).get("support", 0) for name in diseases}
    recall = {name: classes.get(name, {}).get("recall", 0.0) for name in diseases}
    agreement = report["hybrid_outcomes"].get("agreement", {})
    interval = agreement.get("interval")
    # The stricter of the farm-based interval and the simple one counts.
    cases = agreement.get("cases", 0)
    simple = wilson_interval(round((agreement.get("accuracy") or 0) * cases), cases)
    lower = min(interval[0], simple[0]) if interval else None
    weakest = min(recall, key=recall.get) if recall else "none"
    fewest = min(support, key=support.get) if support else "none"
    return {
        "enough_cases": _gate(
            bool(support)
            and support[fewest] >= GATES["test_cases_per_disease"]
            and len(non_plants) >= GATES["test_non_plants"],
            f"fewest: {support.get(fewest, 0)} ({fewest}); non-plants: {len(non_plants)}",
            f"{GATES['test_cases_per_disease']} per disease; "
            f"{GATES['test_non_plants']} non-plants",
        ),
        "non_plants": _gate(
            bool(non_plants)
            and accepted / len(non_plants) <= GATES["non_plants_accepted_at_most"],
            f"{accepted} of {len(non_plants)} accepted",
            f"at most {GATES['non_plants_accepted_at_most']:.0%}",
        ),
        "called_healthy": _gate(
            bool(diseased)
            and healthy / len(diseased) <= GATES["diseased_called_healthy_at_most"],
            f"{healthy} of {len(diseased)} diseased plants",
            f"at most {GATES['diseased_called_healthy_at_most']:.0%}",
        ),
        "agreement": _gate(
            lower is not None and lower >= GATES["agreement_accuracy_lower_bound"],
            "too few farms" if lower is None else f"lower bound {lower:.1%}",
            f"at least {GATES['agreement_accuracy_lower_bound']:.0%}",
        ),
        "recall": _gate(
            bool(recall) and recall[weakest] >= GATES["disease_recall_at_least"],
            f"weakest: {weakest} {recall.get(weakest, 0):.1%}",
            f"at least {GATES['disease_recall_at_least']:.0%} for every disease",
        ),
    }


def main() -> None:  # pylint: disable=too-many-locals
    """Open the sealed test split once for the current candidate."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--database", type=Path)
    args = parser.parse_args()
    source = args.folder / "calibration-candidate.json"
    try:
        calibration = read_calibration(source)
        cases, groups = cases_in_split(args.folder, "test")
        if not cases:
            raise DatasetError("The test split has no cases.")
        openings = log_test_opening(args.folder, "release candidate")
        items = list(measure_cases(cases, args.database, calibration))
    except ValueError as error:
        raise SystemExit(str(error)) from error
    report = build_report(items, groups)
    report["test_openings"] = openings
    diseases = {
        disease for crop in {case.crop for case in cases}
        for disease in active_diseases(args.database, crop)
    }
    gates = check_gates(items, report, diseases)
    content = json.loads(source.read_text(encoding="utf-8"))
    content["release_gates"] = gates
    content["released"] = all(item["passed"] for item in gates.values())
    content["test_openings"] = openings
    (args.folder / "report-release.json").write_text(
        json.dumps({"gates": gates, **report}, indent=2), encoding="utf-8"
    )
    print(as_markdown(report, "CropGuard release test"))
    for name, item in gates.items():
        print(f"{'PASS' if item['passed'] else 'FAIL'}  {name}: "
              f"{item['found']} (needed: {item['needed']})")
    if openings > 1:
        print(f"Warning: the test split was opened {openings} times. "
              "Each extra look makes its result less trustworthy.")
    if not content["released"]:
        raise SystemExit("Not released. Nothing was activated.")
    target = args.folder / "calibration.json"
    target.write_text(json.dumps(content, indent=1), encoding="utf-8")
    print(f"Released: {target}. Copy it to models/calibration.json to activate it.")


if __name__ == "__main__":
    main()
