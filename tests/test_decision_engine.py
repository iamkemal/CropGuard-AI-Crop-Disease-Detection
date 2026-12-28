"""Verify the decision table for every combination of photo and symptom evidence."""

import itertools
import unittest
from dataclasses import replace

from app.services.decision_engine import (
    NAMING_OUTCOMES,
    OUTCOMES,
    PHOTO_STATES,
    SYMPTOM_STATES,
    PhotoEvidence,
    SymptomEvidenceState,
    assess_photo,
    decide,
    symptoms_to_check,
)
from app.services.image_classifier import VIEW_COUNT
from app.services.image_quality import ImageQuality
from tests.support import LATE_BLIGHT_PREDICTION


RECOGNIZABLE = {"early_blight", "late_blight"}
GOOD_PHOTO = ImageQuality(1200, 900, 120.0, 50.0, 500.0)
LATE_BLIGHT = replace(LATE_BLIGHT_PREDICTION, view_agreement=VIEW_COUNT)
USABLE = PhotoEvidence("usable", disease_slug="late_blight")
HEALTHY = PhotoEvidence("usable", healthy=True)


def symptoms(state: str, *diseases: str) -> SymptomEvidenceState:
    """Build symptom evidence in a readable way."""
    return SymptomEvidenceState(state, diseases)


class DecisionTableTests(unittest.TestCase):
    """Verify outcomes without a database, Flask or TensorFlow."""
    def outcome(self, photo: PhotoEvidence, evidence: SymptomEvidenceState) -> str:
        """Return the outcome of one pair."""
        return decide(photo, evidence, RECOGNIZABLE).outcome

    def test_every_state_pair_has_exactly_one_known_outcome(self) -> None:
        """Verify all 20 state pairs, with each kind of usable photo."""
        seen = set()
        for photo_state, symptom_state in itertools.product(PHOTO_STATES, SYMPTOM_STATES):
            names = {
                "none": (), "clear": ("early_blight",),
            }.get(symptom_state, ("early_blight", "late_blight"))
            for healthy in ((False, True) if photo_state == "usable" else (False,)):
                photo = PhotoEvidence(
                    photo_state, "reason",
                    "late_blight" if photo_state == "usable" and not healthy else None,
                    healthy,
                )
                result = decide(photo, symptoms(symptom_state, *names), RECOGNIZABLE)
                with self.subTest(photo=photo, symptoms=symptom_state):
                    self.assertIn(result.outcome, OUTCOMES)
                    self.assertTrue(result.reasons)
                    self.assertEqual(
                        result.disease_slug is not None, result.outcome in NAMING_OUTCOMES
                    )
                seen.add(result.outcome)
        seen.add(self.outcome(USABLE, symptoms("clear", "late_blight")))
        self.assertEqual(seen, set(OUTCOMES))

    def test_same_disease_is_agreement(self) -> None:
        """Verify agreement needs both engines to name one disease."""
        self.assertEqual(
            self.outcome(USABLE, symptoms("clear", "late_blight")), "agreement"
        )

    def test_different_diseases_are_a_conflict_without_a_winner(self) -> None:
        """Verify the original disagreement is stated and never settled by a score."""
        result = decide(USABLE, symptoms("clear", "early_blight"), RECOGNIZABLE)
        self.assertEqual(result.outcome, "conflict")
        self.assertIsNone(result.disease_slug)

    def test_healthy_photo_never_cancels_symptoms(self) -> None:
        """Verify reported symptoms remain visible beside a healthy photo result."""
        self.assertEqual(
            self.outcome(HEALTHY, symptoms("clear", "early_blight")), "conflict"
        )
        self.assertEqual(self.outcome(HEALTHY, symptoms("none")), "inconclusive")

    def test_unlearned_disease_is_a_known_gap_not_a_conflict(self) -> None:
        """Verify bacterial wilt is not contradicted by a model that never saw it."""
        for photo in (USABLE, HEALTHY):
            result = decide(photo, symptoms("clear", "bacterial_wilt"), RECOGNIZABLE)
            self.assertEqual(result.outcome, "symptoms_only")
            self.assertEqual(result.reasons, ("photo_cannot_recognize",))
            self.assertEqual(result.disease_slug, "bacterial_wilt")

    def test_photo_alone_never_names_a_disease(self) -> None:
        """Verify a usable photo needs at least some symptom support."""
        self.assertEqual(self.outcome(USABLE, symptoms("none")), "inconclusive")
        self.assertEqual(
            self.outcome(USABLE, symptoms("partial", "early_blight")), "inconclusive"
        )
        for state in ("partial", "tied"):
            self.assertEqual(
                self.outcome(USABLE, symptoms(state, "early_blight", "late_blight")),
                "photo_supported",
            )

    def test_unused_photo_gives_its_reason(self) -> None:
        """Verify each kind of unused photo leads to its own outcome."""
        for state, expected in (
            ("none", "inconclusive"),
            ("uncertain", "inconclusive"),
            ("outside_scope", "unsupported"),
            ("unsuitable", "unsuitable_photo"),
        ):
            photo = PhotoEvidence(state, "why")
            self.assertEqual(self.outcome(photo, symptoms("none")), expected)
            result = decide(photo, symptoms("clear", "early_blight"), RECOGNIZABLE)
            self.assertEqual((result.outcome, result.reasons), ("symptoms_only", ("why",)))


class PhotoEvidenceTests(unittest.TestCase):
    """Verify how a photo result becomes one evidence state."""
    def test_all_model_statuses_have_a_state(self) -> None:
        """Verify every stored prediction status is handled."""
        for status, state in (
            ("disease_predicted", "usable"),
            ("healthy", "usable"),
            ("low_score", "uncertain"),
            ("crop_mismatch", "outside_scope"),
            ("unsupported_crop", "outside_scope"),
            ("unmapped_disease", "outside_scope"),
        ):
            evidence = assess_photo(replace(LATE_BLIGHT, status=status), GOOD_PHOTO)
            self.assertEqual(evidence.state, state, status)

    def test_changed_answer_between_views_is_uncertain(self) -> None:
        """Verify one different answer among the eight views is enough."""
        evidence = assess_photo(replace(LATE_BLIGHT, view_agreement=7), GOOD_PHOTO)
        self.assertEqual((evidence.state, evidence.reason), ("uncertain", "views_disagree"))

    def test_blank_photo_is_unsuitable_despite_a_high_score(self) -> None:
        """Verify a covered lens cannot support a disease."""
        blank = replace(GOOD_PHOTO, contrast=0.0)
        self.assertEqual(assess_photo(LATE_BLIGHT, blank).state, "unsuitable")

    def test_warnings_do_not_block_a_photo(self) -> None:
        """Verify unvalidated quality limits only give advice."""
        poor = ImageQuality(200, 200, 40.0, 30.0, 20.0)
        self.assertEqual(
            set(poor.warnings), {"photo_dark", "photo_blurry", "photo_small"}
        )
        self.assertEqual(assess_photo(LATE_BLIGHT, poor).state, "usable")

    def test_missing_photo_and_failed_analysis_are_told_apart(self) -> None:
        """Verify the farmer learns whether a photo was missing or not analyzed."""
        self.assertEqual(assess_photo(None, None).reason, "no_photo")
        self.assertEqual(assess_photo(None, GOOD_PHOTO).reason, "photo_not_analyzed")

    def test_signs_to_check_separate_the_diseases(self) -> None:
        """Verify shared and already selected signs are not suggested."""
        signs = {"one": ("shared", "seen", "own"), "two": ("shared", "other")}
        self.assertEqual(symptoms_to_check("one", ["one", "two"], signs, ["seen"]), ("own",))


if __name__ == "__main__":
    unittest.main()
