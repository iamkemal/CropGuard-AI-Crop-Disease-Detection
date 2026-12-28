"""Collect independent expert labels for cases that farmers allowed."""

import re
from collections import Counter

from flask import abort, flash, g, redirect, render_template, request, url_for
from flask_babel import gettext as _

from app.blueprints.admin.blueprint import admin_bp
from app.blueprints.auth.routes import roles_required
from app.database import get_db
from app.services.review_service import METHODS, consented_cases, save_review


FARM_CODE_PATTERN = re.compile(r"[A-Za-z0-9_-]{0,40}\Z")


def _other_labels() -> list[tuple[str, str]]:
    return [
        ("healthy", _("Healthy plant")),
        ("other_disease", _("Another disease or problem")),
        ("other_crop", _("Another crop")),
        ("not_a_plant", _("Not a plant")),
        ("uncertain", _("Cannot be decided")),
    ]


def _methods() -> list[tuple[str, str]]:
    names = {
        "photo": _("Photo only"),
        "field_visit": _("Field visit"),
        "lab_test": _("Laboratory test"),
    }
    return [(value, names[value]) for value in METHODS]


def _labels(crop_slug: str) -> list[tuple[str, str]]:
    diseases = get_db().execute(
        """
        SELECT d.slug, d.name FROM diseases AS d JOIN crops AS c ON c.id = d.crop_id
        WHERE c.slug = ? AND d.is_active = 1 ORDER BY d.name COLLATE NOCASE
        """,
        (crop_slug,),
    ).fetchall()
    return [(row["slug"], row["name"]) for row in diseases] + _other_labels()


def _own_review(case: dict):
    user_id = int(g.user["id"])
    return next(
        (item for item in case["reviews"] if item["reviewer_id"] == user_id), None
    )


@admin_bp.get("/reviews")
@roles_required("admin")
def reviews():
    """List permitted cases and how much settled evidence exists."""
    cases = consented_cases(get_db())
    for case in cases:
        case["mine"] = _own_review(case) is not None
    settled = Counter(case["label"] for case in cases if case["label"])
    names = {
        row["slug"]: row["name"]
        for row in get_db().execute("SELECT slug, name FROM diseases")
    } | dict(_other_labels())
    return render_template(
        "admin/reviews.html",
        cases=cases,
        settled=[
            (names.get(label, label), count) for label, count in settled.most_common()
        ],
        settled_total=sum(settled.values()),
        waiting=sum(1 for case in cases if not case["mine"] and not case["label"]),
    )


@admin_bp.route("/reviews/<int:diagnosis_id>", methods=["GET", "POST"])
@roles_required("admin")
def review_case(diagnosis_id: int):
    """Label one permitted photo without showing any CropGuard result."""
    connection = get_db()
    case = next(
        (item for item in consented_cases(connection) if item["id"] == diagnosis_id),
        None,
    )
    if case is None:
        abort(404)
    labels = _labels(case["crop_slug"])
    if request.method == "POST":
        label = request.form.get("label", "")
        method = request.form.get("method", "")
        farm_code = request.form.get("farm_code", "").strip()
        device = request.form.get("device", "").strip()
        notes = request.form.get("notes", "").strip()
        if (
            label not in dict(labels)
            or method not in METHODS
            or not FARM_CODE_PATTERN.fullmatch(farm_code)
            or len(device) > 60
            or len(notes) > 1000
        ):
            flash(_("Check the review. One of the values is not allowed."), "danger")
            return redirect(url_for("admin.review_case", diagnosis_id=diagnosis_id))
        save_review(connection, {
            "diagnosis_id": diagnosis_id,
            "reviewer_id": int(g.user["id"]),
            "label": label,
            "method": method,
            "notes": notes,
        })
        connection.execute(
            """
            INSERT INTO diagnosis_field_details (diagnosis_id, farm_code, device)
            VALUES (?, ?, ?)
            ON CONFLICT (diagnosis_id) DO UPDATE SET
                farm_code = excluded.farm_code, device = excluded.device
            """,
            (diagnosis_id, farm_code, device),
        )
        connection.commit()
        flash(_("Review saved."), "success")
        return redirect(url_for("admin.reviews"))
    return render_template(
        "admin/review_form.html",
        case=case,
        labels=labels,
        methods=_methods(),
        mine=_own_review(case),
    )
