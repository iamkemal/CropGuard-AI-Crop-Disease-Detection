"""Turn independent expert reviews and farmer consent into usable field cases."""

from __future__ import annotations

import secrets
import sqlite3
from collections import Counter
from typing import Iterable, Mapping


# Labels that are not a disease in the knowledge base.
OTHER_LABELS = ("healthy", "other_disease", "other_crop", "not_a_plant", "uncertain")
METHODS = ("photo", "field_visit", "lab_test")


def settle_reviews(reviews: Iterable[Mapping]) -> str | None:
    """Return the agreed label, or None while the case is still open.

    Laboratory results decide when they agree. Otherwise two reviewers must give
    the same label, with a clear majority when they differ. An "uncertain" review
    settles nothing.
    """
    entries = [item for item in reviews if item["label"] != "uncertain"]
    laboratory = {item["label"] for item in entries if item["method"] == "lab_test"}
    if laboratory:
        return laboratory.pop() if len(laboratory) == 1 else None
    ranked = Counter(item["label"] for item in entries).most_common(2)
    if not ranked or ranked[0][1] < 2:
        return None
    if len(ranked) == 2 and ranked[0][1] == ranked[1][1]:
        return None
    return str(ranked[0][0])


def load_reviews(connection: sqlite3.Connection, diagnosis_id: int) -> list[sqlite3.Row]:
    """Return every review of one diagnosis, oldest first."""
    return connection.execute(
        """
        SELECT r.*, u.username AS reviewer, d.name AS disease_name
        FROM diagnosis_reviews AS r
        LEFT JOIN users AS u ON u.id = r.reviewer_id
        LEFT JOIN diseases AS d ON d.slug = r.label
        WHERE r.diagnosis_id = ?
        ORDER BY r.created_at, r.id
        """,
        (diagnosis_id,),
    ).fetchall()


def save_review(connection: sqlite3.Connection, values: Mapping) -> None:
    """Add a review, or replace the same reviewer's earlier review."""
    connection.execute(
        """
        INSERT INTO diagnosis_reviews
            (diagnosis_id, reviewer_id, label, method, notes)
        VALUES (:diagnosis_id, :reviewer_id, :label, :method, :notes)
        ON CONFLICT (diagnosis_id, reviewer_id) DO UPDATE SET
            label = excluded.label, method = excluded.method,
            notes = excluded.notes, created_at = CURRENT_TIMESTAMP
        """,
        dict(values),
    )


def give_consent(
    connection: sqlite3.Connection, diagnosis_id: int, user_id: int, language: str
) -> None:
    """Record permission to use one case, under a random code instead of a name."""
    known = connection.execute(
        "SELECT farmer_code FROM diagnosis_consents WHERE user_id = ? LIMIT 1",
        (user_id,),
    ).fetchone()
    connection.execute(
        """
        INSERT OR IGNORE INTO diagnosis_consents
            (diagnosis_id, user_id, farmer_code, language)
        VALUES (?, ?, ?, ?)
        """,
        (
            diagnosis_id,
            user_id,
            known[0] if known else f"farmer-{secrets.token_hex(6)}",
            language,
        ),
    )


def withdraw_consent(connection: sqlite3.Connection, diagnosis_id: int) -> None:
    """Remove permission. The case is then left out of every later export."""
    connection.execute(
        "DELETE FROM diagnosis_consents WHERE diagnosis_id = ?", (diagnosis_id,)
    )


def consented_cases(connection: sqlite3.Connection) -> list[dict]:
    """List every permitted case that has a photo, with its settled label."""
    rows = connection.execute(
        """
        SELECT d.id, d.image_path, d.created_at, c.slug AS crop_slug,
               c.name AS crop_name, k.farmer_code,
               COALESCE(f.farm_code, '') AS farm_code,
               COALESCE(f.device, '') AS device
        FROM diagnosis_consents AS k
        JOIN diagnoses AS d ON d.id = k.diagnosis_id
        JOIN crops AS c ON c.id = d.crop_id
        LEFT JOIN diagnosis_field_details AS f ON f.diagnosis_id = d.id
        WHERE d.image_path IS NOT NULL
        ORDER BY d.id
        """
    ).fetchall()
    reviews: dict[int, list[sqlite3.Row]] = {}
    for review in connection.execute("SELECT * FROM diagnosis_reviews ORDER BY id"):
        reviews.setdefault(int(review["diagnosis_id"]), []).append(review)
    cases = []
    for row in rows:
        found = reviews.get(int(row["id"]), [])
        cases.append({
            **dict(row),
            "reviews": found,
            "label": settle_reviews(found),
        })
    return cases
