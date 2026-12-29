"""Calculate transparent accuracy, calibration and comparison measures."""

from __future__ import annotations

from collections import Counter
from math import comb
from typing import Callable, Sequence

import numpy as np


BOOTSTRAP_ROUNDS = 2000


def share(values: Sequence[bool]) -> float | None:
    """Return the share of true values, or None when there is nothing to count."""
    return float(np.mean(values)) if len(values) else None


def group_interval(
    values: Sequence[float],
    groups: Sequence[str],
    statistic: Callable[[np.ndarray], float] = np.mean,
) -> tuple[float, float] | None:
    """Return a 95% interval by resampling whole farms, not single photos.

    With fewer than ten groups the interval would look more certain than it is.
    """
    names = sorted(set(groups))
    if len(names) < 10:
        return None
    data = np.asarray(values, dtype=float)
    labels = np.asarray(groups)
    members = [np.flatnonzero(labels == name) for name in names]
    generator = np.random.default_rng(20261227)
    results = [
        statistic(data[np.concatenate(
            [members[index] for index in generator.integers(0, len(names), len(names))]
        )])
        for _ in range(BOOTSTRAP_ROUNDS)
    ]
    low, high = np.percentile(results, [2.5, 97.5])
    return float(low), float(high)


def wilson_interval(successes: int, total: int) -> tuple[float, float]:
    """Return a 95% interval for a share that also works for zero events."""
    if total == 0:
        return 0.0, 1.0
    z_value = 1.959964
    rate = successes / total
    scale = 1 + z_value**2 / total
    middle = (rate + z_value**2 / (2 * total)) / scale
    spread = z_value * np.sqrt(
        rate * (1 - rate) / total + z_value**2 / (4 * total**2)
    ) / scale
    return max(0.0, float(middle - spread)), min(1.0, float(middle + spread))


def class_report(truth: Sequence[str], answers: Sequence[str | None]) -> dict[str, dict]:
    """Return precision, recall, F1 and support for each true label."""
    report = {}
    for label in sorted(set(truth)):
        right = sum(1 for real, said in zip(truth, answers) if real == said == label)
        support = sum(1 for real in truth if real == label)
        named = sum(1 for said in answers if said == label)
        precision = right / named if named else None
        recall = right / support
        report[label] = {
            "precision": precision,
            "recall": recall,
            "f1": 2 * right / (named + support),
            "support": support,
        }
    return report


def confusion(truth: Sequence[str], answers: Sequence[str | None]) -> dict[str, dict]:
    """Count each answer for each true label. Refusals appear as "no answer"."""
    table: dict[str, Counter] = {}
    for real, said in zip(truth, answers):
        table.setdefault(real, Counter())[said or "no answer"] += 1
    return {label: dict(counts) for label, counts in sorted(table.items())}


def calibration_errors(
    confidence: Sequence[float], correct: Sequence[bool], bins: int = 10
) -> dict:
    """Return the expected calibration error, Brier score and reliability table."""
    scores = np.asarray(confidence, dtype=float)
    hits = np.asarray(correct, dtype=float)
    if scores.size == 0:
        return {"ece": None, "brier": None, "table": []}
    places = np.minimum((scores * bins).astype(int), bins - 1)
    table = []
    error = 0.0
    for place in range(bins):
        inside = places == place
        if inside.any():
            gap = abs(scores[inside].mean() - hits[inside].mean())
            error += inside.mean() * gap
            table.append({
                "from": place / bins,
                "cases": int(inside.sum()),
                "mean_score": float(scores[inside].mean()),
                "correct": float(hits[inside].mean()),
            })
    return {
        "ece": float(error),
        "brier": float(((scores - hits) ** 2).mean()),
        "table": table,
    }


def mcnemar(first: Sequence[bool], second: Sequence[bool]) -> dict:
    """Compare two systems on the same cases with the exact McNemar test."""
    only_first = sum(1 for one, two in zip(first, second) if one and not two)
    only_second = sum(1 for one, two in zip(first, second) if two and not one)
    total = only_first + only_second
    tail = sum(comb(total, count) for count in range(min(only_first, only_second) + 1))
    p_value = min(1.0, 2 * tail / 2**total) if total else 1.0
    return {"only_first": only_first, "only_second": only_second, "p_value": p_value}
