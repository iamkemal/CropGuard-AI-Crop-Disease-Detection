"""Add new knowledge-base records without changing what administrators edited.

Each update has a version number and runs once per database. An update only
inserts records that are missing. It never updates, reactivates or deletes, and a
rule is added whole or not at all.

A record that the original knowledge base or an earlier update added, or found
already present, is never added again. If it is missing now, an administrator
deleted or renamed it, so it stays that way.

A record that was left out only because something it needs was missing was never
in the database. It is stored as unmet, and a later update may offer it again.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

from app.database.knowledge_files import read_updates


BASELINE_VERSION = 1

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class KnowledgeUpdate:
    """Describe new records using the same field order as the lists in seed.py."""
    version: int
    name: str
    diseases: tuple[tuple, ...] = ()
    symptoms: tuple[tuple, ...] = ()
    disease_symptoms: tuple[tuple, ...] = ()
    rules: tuple[tuple, ...] = ()
    treatments: tuple[tuple, ...] = ()


def _offered_records(update: KnowledgeUpdate) -> set[tuple[str, ...]]:
    """Identify every record an update offers, independent of its editable text."""
    return {
        *(("disease", row[0]) for row in update.diseases),
        *(("symptom", row[1]) for row in update.symptoms),
        *(("symptom link", row[0], row[1]) for row in update.disease_symptoms),
        *(("rule", row[0]) for row in update.rules),
        *(("advice", *row) for row in update.treatments),
    }


@dataclass
class _UpdateRun:
    """Collect what one update must not add again and what it left out."""
    connection: sqlite3.Connection
    settled: set[tuple[str, ...]]
    kept: list[tuple[str, ...]] = field(default_factory=list)
    unmet: list[tuple[str, ...]] = field(default_factory=list)

    def may_add(self, record: tuple[str, ...], exists: bool, usable: bool = True) -> bool:
        """Allow only new, complete records and note why others are left out.

        Protection comes first: a record that exists, or that was settled earlier,
        is never treated as unmet, so an administrator's deletion always stands.
        """
        if exists or record in self.settled:
            self.kept.append(record)
            return False
        if not usable:
            self.unmet.append(record)
            return False
        return True


# Reviewed updates are numbered files in updates/. Never edit or renumber a
# released one: databases that already ran it will not run it again.
KNOWLEDGE_UPDATES: tuple[KnowledgeUpdate, ...] = read_updates(KnowledgeUpdate)


def _find_id(
    connection: sqlite3.Connection,
    table: str,
    value: str,
    column: str = "slug",
) -> int | None:
    row = connection.execute(
        f"SELECT id FROM {table} WHERE {column} = ?",
        (value,),
    ).fetchone()
    return int(row[0]) if row is not None else None


def _add_diseases(run: _UpdateRun, update: KnowledgeUpdate) -> None:
    for slug, crop_slug, name, scientific_name, description, cause in update.diseases:
        crop_id = _find_id(run.connection, "crops", crop_slug)
        exists = _find_id(run.connection, "diseases", slug) is not None
        if run.may_add(("disease", slug), exists, crop_id is not None):
            run.connection.execute(
                """
                INSERT INTO diseases
                    (slug, crop_id, name, scientific_name, description, cause)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (slug, crop_id, name, scientific_name, description, cause),
            )


def _add_symptoms(run: _UpdateRun, update: KnowledgeUpdate) -> None:
    for crop_slug, slug, label, description in update.symptoms:
        crop_id = _find_id(run.connection, "crops", crop_slug)
        exists = _find_id(run.connection, "symptoms", slug) is not None
        if run.may_add(("symptom", slug), exists, crop_id is not None):
            run.connection.execute(
                """
                INSERT INTO symptoms (crop_id, slug, label, description)
                VALUES (?, ?, ?, ?)
                """,
                (crop_id, slug, label, description),
            )


def _find_pair(
    connection: sqlite3.Connection, disease_slug: str, symptom_slug: str
) -> tuple[int, int] | None:
    """Return the disease and symptom ids when both exist for the same crop."""
    row = connection.execute(
        """
        SELECT d.id, s.id FROM diseases AS d
        JOIN symptoms AS s ON s.crop_id = d.crop_id
        WHERE d.slug = ? AND s.slug = ?
        """,
        (disease_slug, symptom_slug),
    ).fetchone()
    return (int(row[0]), int(row[1])) if row is not None else None


def _add_symptom_links(run: _UpdateRun, update: KnowledgeUpdate) -> None:
    """Link symptoms to new or existing diseases, keeping every existing link."""
    for disease_slug, symptom_slug, weight, is_key in update.disease_symptoms:
        pair = _find_pair(run.connection, disease_slug, symptom_slug)
        exists = pair is not None and run.connection.execute(
            "SELECT 1 FROM disease_symptoms WHERE disease_id = ? AND symptom_id = ?",
            pair,
        ).fetchone() is not None
        record = ("symptom link", disease_slug, symptom_slug)
        if run.may_add(record, exists, pair is not None):
            run.connection.execute(
                """
                INSERT INTO disease_symptoms (disease_id, symptom_id, weight, is_key)
                VALUES (?, ?, ?, ?)
                """,
                (*pair, weight, is_key),
            )


def _add_advice(run: _UpdateRun, update: KnowledgeUpdate) -> None:
    """Add advice after what a new or existing disease already shows."""
    for disease_slug, category, text in update.treatments:
        disease_id = _find_id(run.connection, "diseases", disease_slug)
        exists = run.connection.execute(
            """
            SELECT 1 FROM treatments
            WHERE disease_id = ? AND category = ? AND recommendation = ?
            """,
            (disease_id, category, text),
        ).fetchone() is not None
        record = ("advice", disease_slug, category, text)
        if run.may_add(record, exists, disease_id is not None):
            run.connection.execute(
                """
                INSERT INTO treatments (disease_id, category, recommendation, sort_order)
                SELECT ?, ?, ?, COALESCE(MAX(sort_order), 0) + 1
                FROM treatments WHERE disease_id = ?
                """,
                (disease_id, category, text, disease_id),
            )


def _add_rules(run: _UpdateRun, update: KnowledgeUpdate) -> None:
    """Insert each new rule with all its conditions, or leave it out completely."""
    for code, disease_slug, *settings, conditions in update.rules:
        pairs = [
            _find_pair(run.connection, disease_slug, symptom_slug)
            for symptom_slug, _condition_type, _weight in conditions
        ]
        exists = _find_id(run.connection, "rules", code, "code") is not None
        if not run.may_add(("rule", code), exists, bool(pairs) and None not in pairs):
            continue
        cursor = run.connection.execute(
            """
            INSERT INTO rules
                (disease_id, code, name, description, minimum_matches,
                 minimum_score, priority)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (pairs[0][0], code, *settings),
        )
        run.connection.executemany(
            """
            INSERT INTO rule_conditions (rule_id, symptom_id, condition_type, weight)
            VALUES (?, ?, ?, ?)
            """,
            (
                (cursor.lastrowid, pair[1], condition_type, weight)
                for pair, (_slug, condition_type, weight) in zip(pairs, conditions)
            ),
        )


def _describe(records: Iterable[tuple[str, ...]]) -> str:
    return "; ".join(" ".join(record) for record in records)


def _record(
    connection: sqlite3.Connection,
    update: KnowledgeUpdate,
    kept: Sequence[tuple[str, ...]] = (),
    unmet: Sequence[tuple[str, ...]] = (),
) -> None:
    connection.execute(
        "INSERT INTO knowledge_updates (version, name, kept, unmet) VALUES (?, ?, ?, ?)",
        (
            update.version,
            update.name,
            json.dumps(kept, ensure_ascii=False),
            json.dumps(unmet, ensure_ascii=False),
        ),
    )


def _unmet_records(connection: sqlite3.Connection, version: int) -> set[tuple[str, ...]]:
    """Return what an applied update could not add because something was missing."""
    row = connection.execute(
        "SELECT unmet FROM knowledge_updates WHERE version = ?",
        (version,),
    ).fetchone()
    return {tuple(record) for record in json.loads(row[0])}


def apply_knowledge_updates(
    connection: sqlite3.Connection,
    baseline: KnowledgeUpdate,
    seed_baseline: Callable[[sqlite3.Connection], None],
    updates: Sequence[KnowledgeUpdate] | None = None,
) -> None:
    """Seed a new database, adopt an existing one, then run each new update once.

    The caller owns the transaction, so a failed update leaves nothing behind.
    """
    pending = KNOWLEDGE_UPDATES if updates is None else updates
    versions = [update.version for update in pending]
    if versions != sorted(set(versions)) or any(
        version <= BASELINE_VERSION for version in versions
    ):
        raise ValueError("Knowledge updates need unique, increasing version numbers.")

    # Take the write lock first so two starting processes cannot both apply.
    connection.execute("BEGIN IMMEDIATE")
    applied = {
        int(row[0]) for row in connection.execute("SELECT version FROM knowledge_updates")
    }

    if BASELINE_VERSION not in applied:
        has_knowledge = connection.execute(
            "SELECT EXISTS (SELECT 1 FROM crops)"
        ).fetchone()[0]
        if not has_knowledge:
            seed_baseline(connection)
        _record(connection, baseline)

    settled = _offered_records(baseline)
    for update in pending:
        if update.version not in applied:
            run = _UpdateRun(connection, settled)
            _add_diseases(run, update)
            _add_symptoms(run, update)
            _add_symptom_links(run, update)
            _add_advice(run, update)
            _add_rules(run, update)
            _record(connection, update, run.kept, run.unmet)
            if run.kept or run.unmet:
                LOGGER.warning(
                    "Knowledge update %s kept unchanged: %s. Missing requirements: %s.",
                    update.version,
                    _describe(run.kept) or "none",
                    _describe(run.unmet) or "none",
                )
        # Unmet records were never in the database, so they stay eligible.
        settled |= _offered_records(update) - _unmet_records(connection, update.version)
