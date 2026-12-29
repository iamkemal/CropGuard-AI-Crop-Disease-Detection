"""Measure the photo model, Rule Engine and hybrid decision on the same cases.

Usage:  python -m evaluation.evaluate DATA_FOLDER --split validation
        python -m evaluation.evaluate DATA_FOLDER --split test --open-test "reason"

Every opening of the test split is written to test_log.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from evaluation.dataset import DatasetError, cases_in_split
from evaluation.metrics import (
    calibration_errors,
    class_report,
    confusion,
    group_interval,
    mcnemar,
    share,
)
from evaluation.systems import (
    Measured,
    hybrid_answer,
    measure_cases,
    photo_answer,
    photo_ranking,
    rule_ranking,
)


def _first(ranking: list[str]) -> str | None:
    return ranking[0] if ranking else None


def _system(
    truth: list[str], answers: list[str | None], groups: list[str]
) -> dict:
    right = [real == said for real, said in zip(truth, answers)]
    classes = class_report(truth, answers)
    answered = [value for value, said in zip(right, answers) if said is not None]
    return {
        "accuracy": share(right),
        "accuracy_interval": group_interval(right, groups) if right else None,
        "balanced_accuracy": (
            float(np.mean([row["recall"] for row in classes.values()])) if classes else None
        ),
        "answered": share([said is not None for said in answers]),
        "accuracy_when_answered": share(answered),
        "classes": classes,
        "confusion": confusion(truth, answers),
    }


def build_report(  # pylint: disable=too-many-locals
    items: list[Measured], groups: list[str]
) -> dict:
    """Summarize all three systems. Cases that need a refusal are kept apart."""
    pairs = [(item, group) for item, group in zip(items, groups) if item.case.should_answer]
    inside = [item for item, _group in pairs]
    inner_groups = [group for _item, group in pairs]
    truth = [item.case.label for item in inside]
    photo = [photo_answer(item) for item in inside]
    hybrid = [hybrid_answer(item) for item in inside]
    rules = [_first(rule_ranking(item)) for item in inside]
    first_photo = [_first(photo_ranking(item)) for item in inside]
    photo_right = [said == real for said, real in zip(first_photo, truth)]

    outcomes: dict[str, dict] = {}
    for item, group in zip(items, groups):
        entry = outcomes.setdefault(
            item.decision.outcome, {"cases": 0, "right": [], "groups": []}
        )
        entry["cases"] += 1
        if hybrid_answer(item) is not None:
            entry["right"].append(hybrid_answer(item) == item.case.label)
            entry["groups"].append(group)
    refusals = {}
    for label in sorted({item.case.label for item in items if not item.case.should_answer}):
        chosen = [item for item in items if item.case.label == label]
        refusals[label] = {
            "cases": len(chosen),
            "photo_accepted": share([photo_answer(item) is not None for item in chosen]),
            "hybrid_named_a_disease": share(
                [hybrid_answer(item) is not None for item in chosen]
            ),
        }
    diseased = [item for item in inside if item.case.label != "healthy"]
    return {
        "cases": len(items),
        "groups": len(set(groups)),
        "labels": dict(Counter(item.case.label for item in items)),
        "photo_first_answer": {
            **_system(truth, first_photo, inner_groups),
            "top3": share([real in photo_ranking(item)[:3]
                           for real, item in zip(truth, inside)]),
            "calibration": calibration_errors(
                [max(item.prediction.probabilities) for item in inside], photo_right
            ),
        },
        "photo_usable_answer": _system(truth, photo, inner_groups),
        "rule_engine": {
            **_system(truth, rules, inner_groups),
            "top3": share([real in rule_ranking(item)[:3]
                           for real, item in zip(truth, inside)]),
            "tied": share([item.decision.symptoms.state == "tied" for item in inside]),
            "insufficient": share(
                [item.decision.symptoms.state in {"none", "partial"} for item in inside]
            ),
        },
        "hybrid": _system(truth, hybrid, inner_groups),
        "hybrid_outcomes": {
            name: {
                "cases": entry["cases"],
                "accuracy": share(entry["right"]),
                "interval": (
                    group_interval(entry["right"], entry["groups"])
                    if entry["right"] else None
                ),
            }
            for name, entry in sorted(outcomes.items())
        },
        "hybrid_against_rules": mcnemar(
            [said == real for said, real in zip(hybrid, truth)],
            [said == real for said, real in zip(rules, truth)],
        ),
        "hybrid_against_photo": mcnemar(
            [said == real for said, real in zip(hybrid, truth)], photo_right
        ),
        "should_refuse": refusals,
        "diseased_called_healthy": share(
            [photo_answer(item) == "healthy" for item in diseased]
        ),
        "good_photos_rejected_as_unsuitable": share(
            [item.decision.photo.state == "unsuitable" for item in inside]
        ),
    }


def _percent(value: float | None) -> str:
    return "not measurable" if value is None else f"{value:.1%}"


def _interval(value) -> str:
    return "too few farms for an interval" if value is None else (
        f"95% interval {value[0]:.1%} to {value[1]:.1%}"
    )


def as_markdown(report: dict, title: str) -> str:
    """Write a short, readable summary beside the complete JSON report."""
    lines = [
        f"# {title}", "",
        f"{report['cases']} cases from {report['groups']} independent groups.", "",
        "| System | Correct, all cases | Interval | Balanced | Answered | "
        "Correct when answered |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for key, name in (
        ("photo_first_answer", "Photo model, first answer"),
        ("photo_usable_answer", "Photo model, usable answers"),
        ("rule_engine", "Rule Engine"),
        ("hybrid", "Hybrid decision"),
    ):
        row = report[key]
        lines.append(
            f"| {name} | {_percent(row['accuracy'])} | "
            f"{_interval(row['accuracy_interval'])} | "
            f"{_percent(row['balanced_accuracy'])} | {_percent(row['answered'])} | "
            f"{_percent(row['accuracy_when_answered'])} |"
        )
    lines += ["", "## Hybrid outcomes", "", "| Outcome | Cases | Correct |", "| --- | --- | --- |"]
    lines += [
        f"| {name} | {row['cases']} | {_percent(row['accuracy'])} |"
        for name, row in report["hybrid_outcomes"].items()
    ]
    lines += ["", "These figures describe only this dataset.", ""]
    return "\n".join(lines)


def log_test_opening(folder: Path, reason: str) -> int:
    """Record each use of the sealed test split and return how often it was used."""
    path = folder / "test_log.csv"
    is_new = not path.is_file()
    with path.open("a", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        if is_new:
            writer.writerow(("opened_at", "reason"))
        writer.writerow((datetime.now(timezone.utc).isoformat(timespec="seconds"), reason))
    with path.open(encoding="utf-8", newline="") as source:
        return sum(1 for _row in csv.reader(source)) - 1


def main() -> None:
    """Write a JSON and a Markdown report into the dataset folder."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--open-test", metavar="REASON")
    parser.add_argument("--database", type=Path, help="Read-only knowledge database.")
    args = parser.parse_args()
    if args.split == "test" and not args.open_test:
        parser.error('The test split is sealed. Give a reason: --open-test "reason"')
    try:
        cases, groups = cases_in_split(args.folder, args.split)
        if not cases:
            raise DatasetError("This split has no cases.")
        openings = (
            log_test_opening(args.folder, args.open_test) if args.split == "test" else 0
        )
        report = build_report(list(measure_cases(cases, args.database)), groups)
    except DatasetError as error:
        raise SystemExit(str(error)) from error
    report["test_openings"] = openings
    stem = args.folder / f"report-{args.split}"
    stem.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    text = as_markdown(report, f"CropGuard evaluation: {args.split} split")
    stem.with_suffix(".md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
