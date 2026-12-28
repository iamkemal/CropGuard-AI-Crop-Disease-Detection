"""Turn expert-reviewed CSV records into numbered knowledge updates.

The CSV files in data/ are a working list. Nothing in them reaches the
application until a disease is marked "reviewed", needs no confirmation, and
passes the checks below. The result is a JSON file that can be read and approved
before it is installed.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Sequence


DATA_DIRECTORY = Path(__file__).with_name("data")
UPDATE_DIRECTORY = Path(__file__).with_name("updates")
FIELDS = ("diseases", "symptoms", "disease_symptoms", "rules", "treatments")


class KnowledgeFileError(ValueError):
    """Raised when reviewed records are incomplete or contradict each other."""


def _rows(directory: Path, name: str) -> list[dict[str, str]]:
    with (directory / f"{name}.csv").open(encoding="utf-8-sig", newline="") as source:
        return [
            {key: (value or "").strip() for key, value in row.items() if key}
            for row in csv.DictReader(source)
        ]


def _conditions(directory: Path) -> dict[str, list[tuple[str, str, float]]]:
    found: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for row in _rows(directory, "rule_conditions"):
        found[row["rule_code"]].append(
            (row["symptom_slug"], row["condition_type"], float(row["weight"]))
        )
    return found


def _is_reviewed(row: dict[str, str]) -> bool:
    return row["content_status"] == "reviewed" and row["requires_confirmation"] == "0"


def _check_rules(
    rules: Sequence[dict], conditions: dict, existing: dict[frozenset, str]
) -> list[str]:
    """Find rules that cannot work or cannot tell two diseases apart."""
    problems = []
    seen = dict(existing)
    for rule in rules:
        code = rule["code"]
        parts = conditions.get(code, [])
        if len(parts) < 2:
            problems.append(f"Rule {code} needs at least two symptoms.")
        if not any(kind == "required" for _slug, kind, _weight in parts):
            problems.append(f"Rule {code} has no required symptom.")
        signature = frozenset((slug, kind) for slug, kind, _weight in parts)
        other = seen.setdefault(signature, rule["disease_slug"])
        if other != rule["disease_slug"]:
            problems.append(
                f"Rule {code} has the same symptoms as a rule for {other}. "
                "The engine could not tell these diseases apart."
            )
    return problems


def collect_reviewed(  # pylint: disable=too-many-locals
    baseline, updates: Iterable, directory: Path = DATA_DIRECTORY
) -> tuple[dict[str, list], dict[str, str]]:
    """Return new reviewed records and, for every other disease, why it waits."""
    offered = [baseline, *updates]
    known = {
        "diseases": {row[0] for item in offered for row in item.diseases},
        "symptoms": {row[1] for item in offered for row in item.symptoms},
    }
    waiting: dict[str, str] = {}
    chosen = []
    for row in _rows(directory, "diseases"):
        if row["slug"] in known["diseases"]:
            continue
        if _is_reviewed(row):
            chosen.append(row)
        elif row["content_status"] != "reviewed":
            waiting[row["slug"]] = "waiting for expert review"
        else:
            waiting[row["slug"]] = "needs confirmation"

    slugs = {row["slug"] for row in chosen}
    conditions = _conditions(directory)
    rules = [row for row in _rows(directory, "rules") if row["disease_slug"] in slugs]
    links = [
        row for row in _rows(directory, "disease_symptoms") if row["disease_slug"] in slugs
    ]
    advice = [
        row for row in _rows(directory, "recommendations") if row["disease_slug"] in slugs
    ]
    symptoms = {row["slug"]: row for row in _rows(directory, "symptoms")}
    needed = {row["symptom_slug"] for row in links} | {
        slug for rule in rules for slug, _kind, _weight in conditions.get(rule["code"], [])
    }

    existing = {
        frozenset((slug, kind) for slug, kind, _weight in rule[-1]): rule[1]
        for item in offered
        for rule in item.rules
    }
    problems = _check_rules(rules, conditions, existing)
    problems += [
        f"Symptom {slug} is not listed in symptoms.csv."
        for slug in sorted(needed - set(symptoms) - known["symptoms"])
    ]
    for row in chosen:
        for field in ("name", "description", "cause"):
            if not row[field]:
                problems.append(f"Disease {row['slug']} has no {field}.")
        if row["slug"] not in {rule["disease_slug"] for rule in rules}:
            problems.append(f"Disease {row['slug']} has no rule.")
        if row["slug"] not in {item["disease_slug"] for item in advice}:
            problems.append(f"Disease {row['slug']} has no recommendation.")
    if problems:
        raise KnowledgeFileError("\n".join(problems))

    records = {
        "diseases": [
            [
                row["slug"], row["crop"], row["name"], row["scientific_name"] or None,
                row["description"], row["cause"],
            ]
            for row in chosen
        ],
        "symptoms": [
            [symptoms[slug]["crop"], slug, symptoms[slug]["label"],
             symptoms[slug]["description"]]
            for slug in sorted(needed - known["symptoms"])
        ],
        "disease_symptoms": [
            [row["disease_slug"], row["symptom_slug"], float(row["weight"]),
             int(row["is_key"])]
            for row in links
        ],
        "rules": [
            [
                row["code"], row["disease_slug"], row["name"], row["description"],
                int(row["minimum_matches"]), float(row["minimum_score"]),
                int(row["priority"]), [list(part) for part in conditions[row["code"]]],
            ]
            for row in rules
        ],
        "treatments": [
            [row["disease_slug"], row["category"], row["recommendation"]]
            for row in sorted(advice, key=lambda item: int(item["sort_order"]))
        ],
    }
    return records, waiting


def write_update(
    records: dict[str, list], version: int, name: str, directory: Path = UPDATE_DIRECTORY
) -> Path:
    """Write a new update file and refuse to replace a released one."""
    path = directory / f"{version:04d}.json"
    content = {"version": version, "name": name, **records}
    with path.open("x", encoding="utf-8", newline="\n") as target:
        json.dump(content, target, ensure_ascii=False, indent=2)
        target.write("\n")
    return path


def _frozen(value):
    return tuple(_frozen(item) for item in value) if isinstance(value, list) else value


def read_updates(factory, directory: Path = UPDATE_DIRECTORY) -> tuple:
    """Load every released update file in version order."""
    updates = []
    for path in sorted(directory.glob("[0-9]*.json")):
        content = json.loads(path.read_text(encoding="utf-8"))
        if path.stem != f"{content['version']:04d}":
            raise KnowledgeFileError(f"{path.name} does not match its version number.")
        updates.append(factory(
            version=content["version"],
            name=content["name"],
            **{field: _frozen(content.get(field, [])) for field in FIELDS},
        ))
    return tuple(updates)
