"""Compare photo and symptom evidence and say openly what they support.

This module is a pure decision table: no database, Flask or TensorFlow. The two
engines measure different things, so their scores are never averaged. Agreement
between them is not proof, because neither has been validated on local farms.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

from app.services.image_classifier import HEALTHY_CLASSES, VIEW_COUNT, ImagePrediction
from app.services.image_quality import ImageQuality
from app.services.inference_engine import MINIMUM_EXPLAINED_SHARE, InferenceResult


POLICY_VERSION = "1"

# Starting value taken from the Rule Engine's own explanation text. It has not
# been validated; review it with an agronomist and expert-confirmed field cases.
TIED_MARGIN = 0.1

OUTCOMES = (
    "agreement",
    "photo_supported",
    "symptoms_only",
    "conflict",
    "inconclusive",
    "unsupported",
    "unsuitable_photo",
)
PHOTO_STATES = ("none", "unsuitable", "outside_scope", "uncertain", "usable")
SYMPTOM_STATES = ("none", "partial", "tied", "clear")

# Outcomes that name one disease. The others ask for more evidence.
NAMING_OUTCOMES = frozenset({"agreement", "photo_supported", "symptoms_only"})


@dataclass(frozen=True)
class PhotoEvidence:
    """Reduce the photo result to one state, with the reason for it."""
    state: str
    reason: str = ""
    disease_slug: str | None = None
    healthy: bool = False


@dataclass(frozen=True)
class SymptomEvidenceState:
    """Reduce the Rule Engine result to one state.

    diseases holds the clear leader, every tied disease, or every disease that
    has partial evidence.
    """
    state: str
    diseases: tuple[str, ...] = ()


@dataclass(frozen=True)
class Decision:
    """State the outcome, its reasons, and the diseases each engine supports."""
    outcome: str
    reasons: tuple[str, ...]
    photo: PhotoEvidence
    symptoms: SymptomEvidenceState
    disease_slug: str | None = None
    policy_version: str = field(default=POLICY_VERSION)


# Each return is one row of the published decision table.
def assess_photo(  # pylint: disable=too-many-return-statements
    prediction: ImagePrediction | None,
    quality: ImageQuality | None,
    calibration=None,
) -> PhotoEvidence:
    """Decide whether a photo result may be compared with the symptoms.

    calibration is only given when a released calibration passed every gate.
    """
    if quality is not None:
        blocked = quality.blocking_reason
        if blocked is None and calibration is not None:
            blocked = calibration.quality_problem(quality)
        if blocked is not None:
            return PhotoEvidence("unsuitable", blocked)
    if prediction is None:
        return PhotoEvidence("none", "photo_not_analyzed" if quality else "no_photo")
    if calibration is not None and not calibration.is_plant(prediction):
        return PhotoEvidence("unsuitable", "photo_not_plant")
    if prediction.status in {"unsupported_crop", "crop_mismatch", "unmapped_disease"}:
        return PhotoEvidence("outside_scope", prediction.status)
    if prediction.status == "low_score":
        return PhotoEvidence("uncertain", "low_score")
    if prediction.view_agreement not in (None, VIEW_COUNT):
        return PhotoEvidence("uncertain", "views_disagree")
    if calibration is not None and not calibration.is_confident(prediction):
        return PhotoEvidence("uncertain", "low_score")
    return PhotoEvidence(
        "usable",
        disease_slug=prediction.disease_slug,
        healthy=prediction.class_label in HEALTHY_CLASSES,
    )


def assess_symptoms(result: InferenceResult) -> SymptomEvidenceState:
    """Reduce ranked candidates and partly matched rules to one state."""
    strong = [item for item in result.candidates if item.explained_count >= 2]
    if strong:
        leader = strong[0]
        close = [
            item.slug
            for item in strong
            if leader.match_score - item.match_score <= TIED_MARGIN
        ]
        if len(close) == 1:
            return SymptomEvidenceState("clear", (leader.slug,))
        return SymptomEvidenceState("tied", tuple(close))

    needed = MINIMUM_EXPLAINED_SHARE * len(result.selected_symptoms)
    partial = dict.fromkeys(
        rule.disease_slug
        for rule in result.rule_evidence
        if len(rule.matched_symptoms) >= needed
    )
    if partial:
        return SymptomEvidenceState("partial", tuple(partial))
    return SymptomEvidenceState("none")


def _decide_usable(  # pylint: disable=too-many-return-statements
    photo: PhotoEvidence,
    symptoms: SymptomEvidenceState,
    recognizable: frozenset[str],
) -> tuple[str, tuple[str, ...], str | None]:
    """Compare a usable photo with the symptoms.

    A disease that the photo model never learned cannot contradict it, so that
    known gap is reported as a gap and not as a conflict.
    """
    named = symptoms.diseases
    known = any(slug in recognizable for slug in named)

    if symptoms.state == "clear":
        if photo.disease_slug == named[0]:
            return "agreement", ("same_disease",), named[0]
        if not known:
            return "symptoms_only", ("photo_cannot_recognize",), named[0]
        reason = "healthy_photo" if photo.healthy else "different_disease"
        return "conflict", (reason,), None

    if photo.disease_slug is not None and photo.disease_slug in named:
        reason = "symptoms_tied" if symptoms.state == "tied" else "symptoms_partial"
        return "photo_supported", (reason,), photo.disease_slug

    if symptoms.state == "tied" and known:
        reason = "healthy_photo" if photo.healthy else "different_disease"
        return "conflict", (reason,), None

    if photo.healthy:
        return "inconclusive", ("healthy_not_proof",), None
    if symptoms.state == "none":
        return "inconclusive", ("photo_only",), None
    return "inconclusive", ("symptoms_do_not_support_photo",), None


def decide(
    photo: PhotoEvidence,
    symptoms: SymptomEvidenceState,
    recognizable: Iterable[str],
) -> Decision:
    """Turn every pair of evidence states into exactly one outcome."""
    if photo.state == "usable":
        outcome, reasons, disease = _decide_usable(
            photo, symptoms, frozenset(recognizable)
        )
    elif symptoms.state == "clear":
        outcome, reasons, disease = (
            "symptoms_only", (photo.reason,), symptoms.diseases[0]
        )
    else:
        outcome = {
            "outside_scope": "unsupported",
            "unsuitable": "unsuitable_photo",
        }.get(photo.state, "inconclusive")
        reasons = (photo.reason, f"symptoms_{symptoms.state}")
        disease = None
    return Decision(outcome, reasons, photo, symptoms, disease)


def unexplained_symptoms(
    result: InferenceResult, disease_slug: str | None
) -> tuple[str, ...]:
    """Name selected symptoms that the leading disease does not explain."""
    for candidate in result.candidates:
        if candidate.slug == disease_slug:
            explained = {item.slug for item in candidate.matched_symptoms}
            return tuple(
                item.slug
                for item in result.selected_symptoms
                if item.slug not in explained
            )
    return ()


def symptoms_to_check(
    first: str | None,
    others: Iterable[str],
    signs: Mapping[str, tuple[str, ...]],
    selected: Iterable[str],
) -> tuple[str, ...]:
    """Name unselected signs of one disease that the other diseases do not share."""
    if first is None:
        return ()
    shared = {sign for other in others if other != first for sign in signs.get(other, ())}
    skipped = shared | set(selected)
    return tuple(sign for sign in signs.get(first, ()) if sign not in skipped)
