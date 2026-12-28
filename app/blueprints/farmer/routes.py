"""Farmer diagnosis, history, disease information, and private upload views."""

import sqlite3
from dataclasses import replace
from pathlib import Path

from flask import (
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_babel import gettext as _
from werkzeug.exceptions import RequestEntityTooLarge

from app.blueprints.auth.routes import roles_required
from app.blueprints.farmer.blueprint import farmer_bp
from app.database import get_db
from app.i18n import consent_text, select_locale
from app.services.calibration import released_calibration
from app.services.decision_engine import POLICY_VERSION
from app.services.decision_service import (
    load_decision,
    make_decision,
    save_decision,
)
from app.services.diagnosis_service import get_diagnosis_symptoms
from app.services.inference_engine import InferenceResult, infer_disease
from app.services.image_classifier import (
    MODEL_PATH,
    MODEL_VERSION,
    ImageClassifierError,
    ImagePrediction,
    predict_crop_image,
)
from app.services.image_quality import ImageQuality, measure_quality
from app.services.review_service import give_consent, withdraw_consent
from app.services.upload_service import UploadValidationError, save_crop_image


@farmer_bp.get("/dashboard")
@roles_required("farmer")
def dashboard():
    """Display the current farmer and their latest diagnosis summary."""
    connection = get_db()
    user_id = int(g.user["id"])
    diagnosis_count = connection.execute(
        "SELECT COUNT(*) FROM diagnoses WHERE user_id = ?",
        (user_id,),
    ).fetchone()[0]
    recent_diagnoses = connection.execute(
        """
        SELECT d.id, d.outcome, d.created_at, c.name AS crop_name,
               candidate.name AS disease_name
        FROM diagnoses AS d
        JOIN crops AS c ON c.id = d.crop_id
        LEFT JOIN diagnosis_candidates AS dc
            ON dc.diagnosis_id = d.id AND dc.rank = 1
        LEFT JOIN diseases AS candidate ON candidate.id = dc.disease_id
        WHERE d.user_id = ?
        ORDER BY d.created_at DESC, d.id DESC
        LIMIT 3
        """,
        (user_id,),
    ).fetchall()
    latest_diagnosis = recent_diagnoses[0] if recent_diagnoses else None
    return render_template(
        "farmer/dashboard.html",
        user=g.user,
        diagnosis_count=diagnosis_count,
        latest_diagnosis=latest_diagnosis,
        recent_diagnoses=recent_diagnoses,
    )


@farmer_bp.get("/crops")
@roles_required("farmer")
def crops():
    """List active crops available for farmer diagnosis."""
    available_crops = get_db().execute(
        """
        SELECT slug, name, description, logo_filename
        FROM crops
        WHERE is_active = 1
        ORDER BY name COLLATE NOCASE
        """
    ).fetchall()
    return render_template("farmer/crops.html", crops=available_crops)


@farmer_bp.route("/crops/<crop_slug>", methods=["GET", "POST"])
@roles_required("farmer")
def crop_diagnosis(crop_slug: str):
    """Validate selected symptoms, optionally store a photo, and save a diagnosis."""
    connection = get_db()
    crop = connection.execute(
        """
        SELECT id, slug, name, description, logo_filename
        FROM crops
        WHERE slug = ? AND is_active = 1
        """,
        (crop_slug,),
    ).fetchone()
    if crop is None:
        abort(404)

    symptoms = connection.execute(
        """
        SELECT slug, label, description
        FROM symptoms
        WHERE crop_id = ? AND is_active = 1
        ORDER BY label COLLATE NOCASE
        """,
        (crop["id"],),
    ).fetchall()
    selected_symptom_slugs = request.form.getlist("symptoms")
    if request.method == "GET":
        return render_template(
            "farmer/diagnose.html",
            crop=crop,
            symptoms=symptoms,
            selected_symptoms=set(),
        )

    try:
        result = infer_disease(connection, crop_slug, selected_symptom_slugs)
    except ValueError as error:
        flash(str(error), "danger")
        return (
            render_template(
                "farmer/diagnose.html",
                crop=crop,
                symptoms=symptoms,
                selected_symptoms=set(selected_symptom_slugs),
            ),
            400,
        )

    uploaded_file = request.files.get("crop_image")
    image_path = None
    image_prediction = None
    image_quality = None
    calibration = _active_calibration()

    if uploaded_file is not None and uploaded_file.filename:
        try:
            image_path = save_crop_image(
                uploaded_file,
                current_app.config["UPLOAD_FOLDER"],
            )
        except UploadValidationError as error:
            flash(str(error), "danger")
            return (
                render_template(
                    "farmer/diagnose.html",
                    crop=crop,
                    symptoms=symptoms,
                    selected_symptoms=set(selected_symptom_slugs),
                ),
                400,
            )

        stored_photo = Path(current_app.config["UPLOAD_FOLDER"]) / image_path
        try:
            image_quality = measure_quality(stored_photo)
        except (OSError, ValueError):
            current_app.logger.exception("Photo quality could not be measured.")

        # Analyze the saved photo using the TensorFlow model.
        try:
            image_prediction = predict_crop_image(
                stored_photo,
                crop_slug,
                include_features=calibration is not None,
            )
            image_prediction = _check_disease_mapping(
                connection, image_prediction, int(crop["id"])
            )
        except ImageClassifierError:
            current_app.logger.exception(
                "AI image classification failed."
            )
            flash(
                "The photo was saved, but AI image analysis "
                "could not be completed. Symptom-based results "
                "are still available.",
                "warning",
            )

    diagnosis_id = _save_diagnosis(
        connection,
        result,
        int(g.user["id"]),
        int(crop["id"]),
        image_path,
    )

    if image_prediction is not None:
        try:
            _save_image_prediction(
                connection,
                diagnosis_id,
                image_prediction,
            )
        except sqlite3.Error:
            current_app.logger.exception(
                "Could not save the AI image prediction."
            )
            flash(
                "The symptom-based diagnosis was saved, "
                "but the AI prediction could not be stored.",
                "warning",
            )

    if current_app.config["HYBRID_DECISION_ENABLED"]:
        _store_decision(
            connection, diagnosis_id, result, image_prediction, image_quality,
            calibration,
        )

    if image_path is not None and request.form.get("research_consent") == "yes":
        _record_consent(connection, diagnosis_id)
    return redirect(url_for("farmer.diagnosis_result", diagnosis_id=diagnosis_id))


def _active_calibration():
    """Return released photo limits, which exist only after field evaluation."""
    if not current_app.config["HYBRID_DECISION_ENABLED"]:
        return None
    return released_calibration(
        current_app.config["CALIBRATION_PATH"], MODEL_PATH, POLICY_VERSION
    )


# Each argument is one independent piece of evidence for the same decision.
def _store_decision(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    connection: sqlite3.Connection,
    diagnosis_id: int,
    result: InferenceResult,
    prediction: ImagePrediction | None,
    quality: ImageQuality | None,
    calibration,
) -> None:
    """Add the combined decision without ever losing the saved diagnosis."""
    try:
        decision = make_decision(connection, result, prediction, quality, calibration)
        save_decision(connection, diagnosis_id, result, decision, prediction, quality)
    except (sqlite3.Error, ValueError):
        current_app.logger.exception("The combined decision could not be stored.")


def _record_consent(connection: sqlite3.Connection, diagnosis_id: int) -> None:
    """Accept consent only if the question was shown in the farmer's language."""
    if consent_text() is None:
        return
    try:
        give_consent(connection, diagnosis_id, int(g.user["id"]), select_locale())
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        current_app.logger.exception("The research consent could not be stored.")


def _save_diagnosis(
    connection: sqlite3.Connection,
    result: InferenceResult,
    user_id: int,
    crop_id: int,
    image_path: str | None,
) -> int:
    try:
        cursor = connection.execute(
            """
            INSERT INTO diagnoses
                (user_id, crop_id, image_path, outcome, confidence_level, explanation)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                crop_id,
                image_path,
                result.outcome,
                result.confidence_level,
                result.explanation,
            ),
        )
        diagnosis_id = int(cursor.lastrowid)

        for symptom in result.selected_symptoms:
            symptom_row = connection.execute(
                "SELECT id FROM symptoms WHERE slug = ?",
                (symptom.slug,),
            ).fetchone()
            if symptom_row is None:
                raise sqlite3.IntegrityError(
                    f"Selected symptom disappeared during diagnosis: {symptom.slug}"
                )
            connection.execute(
                """
                INSERT INTO diagnosis_symptoms (diagnosis_id, symptom_id)
                VALUES (?, ?)
                """,
                (diagnosis_id, int(symptom_row["id"])),
            )

        for rank, candidate in enumerate(result.candidates, start=1):
            matched_rule_codes = ",".join(
                rule.code for rule in candidate.matched_rules
            )
            matched_labels = ", ".join(
                symptom.label for symptom in candidate.matched_symptoms
            )
            candidate_explanation = (
                f"Matched symptoms: {matched_labels}. "
                f"This disease explains {candidate.explained_count} of "
                f"{candidate.selected_count} selected symptoms. "
                f"Weighted rule match: {candidate.match_score:.0%}."
            )
            connection.execute(
                """
                INSERT INTO diagnosis_candidates
                    (diagnosis_id, disease_id, rank, match_score,
                     confidence_level, matched_rule_codes, explanation)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    diagnosis_id,
                    candidate.disease_id,
                    rank,
                    candidate.match_score,
                    candidate.confidence_level,
                    matched_rule_codes,
                    candidate_explanation,
                ),
            )

        connection.commit()
        return diagnosis_id
    except sqlite3.Error:
        connection.rollback()
        if image_path is not None:
            stored_image = Path(current_app.config["UPLOAD_FOLDER"]) / image_path
            stored_image.unlink(missing_ok=True)
        raise


def _check_disease_mapping(
    connection: sqlite3.Connection,
    prediction: ImagePrediction,
    crop_id: int,
) -> ImagePrediction:
    """Accept a predicted disease only when its database record is active."""
    if prediction.status != "disease_predicted":
        return prediction
    disease = connection.execute(
        """
        SELECT 1 FROM diseases
        WHERE slug = ? AND crop_id = ? AND is_active = 1
        """,
        (prediction.disease_slug, crop_id),
    ).fetchone()
    if disease is not None:
        return prediction
    return replace(
        prediction,
        disease_slug=None,
        status="unmapped_disease",
        accepted=False,
    )


def _save_image_prediction(
    connection: sqlite3.Connection,
    diagnosis_id: int,
    prediction: ImagePrediction,
) -> None:
    """Store AI image prediction separately from symptom-based results."""

    try:
        connection.execute(
            """
            INSERT INTO diagnosis_image_predictions (
                diagnosis_id,
                model_name,
                model_version,
                predicted_class,
                display_name,
                predicted_crop,
                disease_slug,
                score_percent,
                status,
                accepted
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                diagnosis_id,
                "MobileNetV2",
                MODEL_VERSION,
                prediction.class_label,
                prediction.display_name,
                prediction.predicted_crop,
                prediction.disease_slug,
                prediction.score_percent,
                prediction.status,
                int(prediction.accepted),
            ),
        )
        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

@farmer_bp.get("/diagnoses/<int:diagnosis_id>")
@roles_required("farmer")
def diagnosis_result(diagnosis_id: int):
    """Display diagnosis evidence only for its owning farmer."""
    connection = get_db()
    diagnosis = connection.execute(
        """
        SELECT d.id, d.image_path, d.outcome, d.confidence_level,
               d.explanation, d.created_at, c.name AS crop_name
        FROM diagnoses AS d
        JOIN crops AS c ON c.id = d.crop_id
        WHERE d.id = ? AND d.user_id = ?
        """,
        (diagnosis_id, int(g.user["id"])),
    ).fetchone()
    if diagnosis is None:
        abort(404)

    selected_symptoms = get_diagnosis_symptoms(connection, diagnosis_id)
    image_prediction = connection.execute(
        """
        SELECT model_name, model_version, predicted_class,
               display_name, predicted_crop, disease_slug,
               score_percent, status, accepted, created_at
        FROM diagnosis_image_predictions
        WHERE diagnosis_id = ?
        """,
        (diagnosis_id,),
    ).fetchone()
    candidate_rows = connection.execute(
        """
        SELECT dc.disease_id, dc.rank, dc.match_score, dc.confidence_level,
               dc.matched_rule_codes, dc.explanation, d.slug, d.name,
               d.scientific_name, d.description, d.cause
        FROM diagnosis_candidates AS dc
        JOIN diseases AS d ON d.id = dc.disease_id
        WHERE dc.diagnosis_id = ?
        ORDER BY dc.rank
        """,
        (diagnosis_id,),
    ).fetchall()
    candidates = []
    for row in candidate_rows:
        candidate = dict(row)
        rule_codes = [
            code for code in candidate["matched_rule_codes"].split(",") if code
        ]
        candidate["rules"] = []
        for code in rule_codes:
            rule = connection.execute(
                "SELECT code, name, description FROM rules WHERE code = ?",
                (code,),
            ).fetchone()
            if rule is not None:
                candidate["rules"].append(rule)
        candidate["treatments"] = connection.execute(
            """
            SELECT category, recommendation
            FROM treatments
            WHERE disease_id = ?
            ORDER BY category, sort_order, id
            """,
            (candidate["disease_id"],),
        ).fetchall()
        candidate["sources"] = connection.execute(
            """
            SELECT s.title, s.organization, s.url
            FROM disease_sources AS ds
            JOIN sources AS s ON s.id = ds.source_id
            WHERE ds.disease_id = ?
            ORDER BY s.organization, s.title
            """,
            (candidate["disease_id"],),
        ).fetchall()
        candidates.append(candidate)

    return render_template(
        "farmer/result.html",
        diagnosis=diagnosis,
        selected_symptoms=selected_symptoms,
        candidates=candidates,
        image_prediction=image_prediction,
        decision=(
            load_decision(connection, diagnosis_id)
            if current_app.config["HYBRID_DECISION_ENABLED"]
            else None
        ),
        has_consent=connection.execute(
            "SELECT 1 FROM diagnosis_consents WHERE diagnosis_id = ?",
            (diagnosis_id,),
        ).fetchone() is not None,
    )


@farmer_bp.post("/diagnoses/<int:diagnosis_id>/withdraw-consent")
@roles_required("farmer")
def withdraw_research_consent(diagnosis_id: int):
    """Let the owner withdraw permission to use one case for testing."""
    connection = get_db()
    owned = connection.execute(
        "SELECT 1 FROM diagnoses WHERE id = ? AND user_id = ?",
        (diagnosis_id, int(g.user["id"])),
    ).fetchone()
    if owned is None:
        abort(404)
    withdraw_consent(connection, diagnosis_id)
    connection.commit()
    flash(_("Your permission was withdrawn for this diagnosis."), "success")
    return redirect(url_for("farmer.diagnosis_result", diagnosis_id=diagnosis_id))


@farmer_bp.get("/history")
@roles_required("farmer")
def history():
    """List the current farmer's previous diagnoses."""
    diagnoses = get_db().execute(
        """
        SELECT d.id, d.outcome, d.confidence_level, d.created_at, d.image_path,
               c.name AS crop_name, candidate.name AS disease_name,
               decision.outcome AS decision_outcome
        FROM diagnoses AS d
        JOIN crops AS c ON c.id = d.crop_id
        LEFT JOIN diagnosis_decisions AS decision ON decision.diagnosis_id = d.id
        LEFT JOIN diagnosis_candidates AS dc
            ON dc.diagnosis_id = d.id AND dc.rank = 1
        LEFT JOIN diseases AS candidate ON candidate.id = dc.disease_id
        WHERE d.user_id = ?
        ORDER BY d.created_at DESC, d.id DESC
        """,
        (int(g.user["id"]),),
    ).fetchall()
    return render_template("farmer/history.html", diagnoses=diagnoses)


@farmer_bp.get("/diagnoses/<int:diagnosis_id>/image")
@roles_required("farmer")
def diagnosis_image(diagnosis_id: int):
    """Serve a private image only after checking diagnosis ownership."""
    diagnosis = get_db().execute(
        """
        SELECT image_path
        FROM diagnoses
        WHERE id = ? AND user_id = ?
        """,
        (diagnosis_id, int(g.user["id"])),
    ).fetchone()
    if diagnosis is None or not diagnosis["image_path"]:
        abort(404)

    filename = diagnosis["image_path"]
    if Path(filename).name != filename:
        abort(404)
    response = send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        filename,
        conditional=True,
    )
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@farmer_bp.get("/diseases/<disease_slug>")
@roles_required("farmer")
def disease_detail(disease_slug: str):
    """Display an active disease and its treatment and reference information."""
    connection = get_db()
    disease = connection.execute(
        """
        SELECT d.id, d.slug, d.name, d.scientific_name, d.description, d.cause,
               c.name AS crop_name
        FROM diseases AS d
        JOIN crops AS c ON c.id = d.crop_id
        WHERE d.slug = ? AND d.is_active = 1
        """,
        (disease_slug,),
    ).fetchone()
    if disease is None:
        abort(404)
    symptoms = connection.execute(
        """
        SELECT s.label, s.description, ds.is_key
        FROM disease_symptoms AS ds
        JOIN symptoms AS s ON s.id = ds.symptom_id
        WHERE ds.disease_id = ? AND s.is_active = 1
        ORDER BY ds.is_key DESC, s.label COLLATE NOCASE
        """,
        (disease["id"],),
    ).fetchall()
    treatments = connection.execute(
        """
        SELECT category, recommendation
        FROM treatments
        WHERE disease_id = ?
        ORDER BY category, sort_order, id
        """,
        (disease["id"],),
    ).fetchall()
    sources = connection.execute(
        """
        SELECT s.title, s.organization, s.url
        FROM disease_sources AS ds
        JOIN sources AS s ON s.id = ds.source_id
        WHERE ds.disease_id = ?
        ORDER BY s.organization, s.title
        """,
        (disease["id"],),
    ).fetchall()
    return render_template(
        "farmer/disease_detail.html",
        disease=disease,
        symptoms=symptoms,
        treatments=treatments,
        sources=sources,
    )


@farmer_bp.errorhandler(RequestEntityTooLarge)
def upload_too_large(_error):
    """Explain the request-size limit using the farmer upload error page."""
    flash("Images must be no larger than 5 MB.", "danger")
    return render_template("errors/413.html"), 413
