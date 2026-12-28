"""Verify symptom-only inference and explanations for stored crop rules."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from itertools import combinations
from pathlib import Path

from app.database.seed import initialize_database
from app.services.inference_engine import (
    UNEXPLAINED_SYMPTOMS_EXPLANATION,
    infer_disease,
)
from tests.support import MIXED_SYMPTOMS


class InferenceEngineTests(unittest.TestCase):
    """Verify rule evidence, ranked diagnoses, and invalid symptom handling."""
    def setUp(self) -> None:
        # unittest closes this context after the test, rather than at the end of setUp.
        temporary_directory = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.database_path = Path(temporary_directory) / "test.sqlite3"
        initialize_database(self.database_path)
        self.connection = self.enterContext(
            closing(sqlite3.connect(self.database_path))
        )

    def test_matches_disease_and_explains_rule_evidence(self) -> None:
        """Verify matching symptoms produce the expected disease and rule explanation."""
        result = infer_disease(
            self.connection,
            "maize",
            (
                "long_cigar_shaped_lesions",
                "maize_lower_leaf_lesions",
                "gray_tan_leaf_lesions",
            ),
        )

        self.assertEqual(result.outcome, "matched")
        self.assertEqual(result.candidates[0].slug, "northern_leaf_blight")
        self.assertEqual(result.candidates[0].match_score, 1.0)
        self.assertEqual(
            result.candidates[0].confidence_level,
            "high",
        )
        self.assertEqual(
            result.candidates[0].matched_rules[0].code,
            "maize_northern_leaf_blight",
        )
        self.assertIn("possible diagnosis", result.explanation)

    def test_returns_multiple_similarly_scored_disease_candidates(self) -> None:
        """Verify similarly scored qualified diseases remain visible as alternatives."""
        result = infer_disease(
            self.connection,
            "tomato",
            (
                "dark_lower_leaf_spots",
                "concentric_rings_in_spots",
                "yellowing_around_leaf_spots",
                "water_soaked_irregular_lesions",
                "white_growth_leaf_underside",
                "firm_brown_fruit_lesions",
            ),
        )

        self.assertEqual(result.outcome, "matched")
        self.assertEqual(
            {candidate.slug for candidate in result.candidates},
            {"early_blight", "late_blight"},
        )
        self.assertIn("similarly strong", result.explanation)

    def test_reports_insufficient_evidence_for_partial_rule(self) -> None:
        """Verify partial rule matches explain the additional evidence required."""
        result = infer_disease(
            self.connection,
            "maize",
            ("long_cigar_shaped_lesions",),
        )

        self.assertEqual(result.outcome, "insufficient_evidence")
        self.assertEqual(result.candidates, ())
        self.assertTrue(result.rule_evidence)
        self.assertEqual(
            result.rule_evidence[0].missing_required_symptoms,
            (),
        )
        self.assertIn("at least 2 matched symptoms", result.explanation)

    def test_reports_no_match_when_symptoms_have_no_rule_conditions(self) -> None:
        """Verify symptoms outside stored rule conditions produce no match."""
        result = infer_disease(
            self.connection,
            "tomato",
            ("general_yellowing_older_leaves",),
        )

        self.assertEqual(result.outcome, "no_match")
        self.assertEqual(result.candidates, ())
        self.assertEqual(result.rule_evidence, ())

    def test_empty_symptom_selection_is_insufficient_evidence(self) -> None:
        """Verify empty symptom selections report insufficient evidence."""
        result = infer_disease(self.connection, "tomato", ())

        self.assertEqual(result.outcome, "insufficient_evidence")
        self.assertEqual(result.confidence_level, "none")

    def symptom_slugs(self, crop_slug: str) -> list[str]:
        """Return every active symptom a farmer can select for one crop."""
        rows = self.connection.execute(
            """
            SELECT s.slug FROM symptoms AS s
            JOIN crops AS c ON c.id = s.crop_id
            WHERE c.slug = ? AND s.is_active = 1
            """,
            (crop_slug,),
        )
        return [row[0] for row in rows]

    def test_symptom_without_any_rule_still_lowers_the_score(self) -> None:
        """Verify an unexplained selection cannot disappear from the denominator."""
        explained = (
            "concentric_rings_in_spots",
            "dark_lower_leaf_spots",
            "yellowing_around_leaf_spots",
        )
        unexplained = "general_yellowing_older_leaves"
        uses = self.connection.execute(
            """
            SELECT COUNT(*) FROM rule_conditions AS rc
            JOIN symptoms AS s ON s.id = rc.symptom_id
            WHERE s.slug = ?
            """,
            (unexplained,),
        ).fetchone()[0]
        self.assertEqual(uses, 0, "This test needs a symptom that no rule uses.")

        exact = infer_disease(self.connection, "tomato", explained)
        extra = infer_disease(self.connection, "tomato", (*explained, unexplained))

        self.assertEqual(exact.candidates[0].match_score, 1.0)
        self.assertEqual(extra.candidates[0].selected_count, 4)
        self.assertEqual(extra.candidates[0].explained_count, 3)
        self.assertEqual(extra.candidates[0].match_score, 0.75)

    def test_deactivated_rule_symptom_stays_in_the_denominator(self) -> None:
        """Verify turning a rule off does not hide its symptoms from the count."""
        self.connection.execute(
            "UPDATE rules SET is_active = 0 WHERE code = 'tomato_bacterial_wilt'"
        )
        result = infer_disease(
            self.connection,
            "tomato",
            (
                "concentric_rings_in_spots",
                "dark_lower_leaf_spots",
                "yellowing_around_leaf_spots",
                "sudden_tomato_wilting",
            ),
        )
        self.assertEqual(result.candidates[0].match_score, 0.75)

    def test_weak_candidate_is_removed_beside_a_strong_one(self) -> None:
        """Verify each disease must pass the safeguard on its own evidence."""
        result = infer_disease(self.connection, "tomato", MIXED_SYMPTOMS)
        qualified = {
            evidence.disease_slug
            for evidence in result.rule_evidence
            if evidence.qualified
        }

        self.assertEqual(qualified, {"early_blight", "late_blight"})
        self.assertEqual(
            [candidate.slug for candidate in result.candidates], ["early_blight"]
        )
        self.assertEqual(result.outcome, "matched")
        self.assertNotIn("Late Blight", result.explanation)

    def test_candidate_exactly_at_the_limit_is_kept(self) -> None:
        """Verify two diseases that each explain half are both still offered."""
        result = infer_disease(
            self.connection,
            "tomato",
            (*MIXED_SYMPTOMS, "firm_brown_fruit_lesions"),
        )
        self.assertEqual(
            {candidate.slug for candidate in result.candidates},
            {"early_blight", "late_blight"},
        )

    def test_unexplained_message_is_true_for_a_single_matching_disease(self) -> None:
        """Verify the message does not claim that several diseases matched."""
        result = infer_disease(
            self.connection,
            "tomato",
            (
                "concentric_rings_in_spots",
                "dark_lower_leaf_spots",
                "tomato_flower_drop",
                "tomato_stunting_bushy_growth",
                "general_yellowing_older_leaves",
            ),
        )
        qualified = {
            evidence.disease_slug
            for evidence in result.rule_evidence
            if evidence.qualified
        }

        self.assertEqual(qualified, {"early_blight"})
        self.assertEqual(result.outcome, "insufficient_evidence")
        self.assertEqual(result.explanation, UNEXPLAINED_SYMPTOMS_EXPLANATION)
        self.assertNotIn("several", result.explanation)

    def test_selecting_every_symptom_offers_no_disease(self) -> None:
        """Verify an all-symptom selection asks for clearer evidence."""
        for crop_slug in ("maize", "tomato"):
            with self.subTest(crop=crop_slug):
                result = infer_disease(
                    self.connection, crop_slug, self.symptom_slugs(crop_slug)
                )
                self.assertEqual(result.outcome, "insufficient_evidence")
                self.assertEqual(result.confidence_level, "none")
                self.assertEqual(result.candidates, ())
                self.assertTrue(
                    result.explanation.startswith(
                        "No matching disease explains at least half"
                    )
                )
                self.assertNotIn("%", result.explanation)

    def test_every_symptom_combination_follows_the_scoring_rules(self) -> None:
        """Verify the scoring rules for every non-empty selection of both crops.

        No two diseases reach a full score, every selected symptom is counted, and
        each offered disease explains at least half of the selection.
        """
        for crop_slug in ("maize", "tomato"):
            slugs = self.symptom_slugs(crop_slug)
            for size in range(1, len(slugs) + 1):
                for selection in combinations(slugs, size):
                    result = infer_disease(self.connection, crop_slug, selection)
                    full_scores = [
                        candidate.slug
                        for candidate in result.candidates
                        if candidate.match_score >= 1.0
                    ]
                    if len(full_scores) > 1:
                        self.fail(f"{selection} gave full scores to {full_scores}")
                    for candidate in result.candidates:
                        if candidate.selected_count != size:
                            self.fail(f"{selection} was counted incorrectly")
                        if candidate.explained_count * 2 < size:
                            self.fail(f"{selection} offered weak {candidate.slug}")

    def test_rejects_symptoms_from_another_crop(self) -> None:
        """Verify symptoms from another crop are rejected before inference."""
        with self.assertRaisesRegex(ValueError, "do not belong to tomato"):
            infer_disease(
                self.connection,
                "tomato",
                ("long_cigar_shaped_lesions",),
            )

    def test_rejects_unknown_crop(self) -> None:
        """Verify inference rejects an unknown crop."""
        with self.assertRaises(LookupError):
            infer_disease(self.connection, "potato", ())

    def test_one_symptom_cannot_outrank_two(self) -> None:
        """Verify a complete one-symptom rule stays below a two-symptom match."""
        disease_id, symptom_id = (
            self.connection.execute(f"SELECT id FROM {table} WHERE slug = ?", (slug,))
            .fetchone()[0]
            for table, slug in (
                ("diseases", "bacterial_wilt"), ("symptoms", "yellowing_around_leaf_spots")
            )
        )
        rule_id = self.connection.execute(
            """
            INSERT INTO rules (disease_id, code, name, description, minimum_matches,
                               minimum_score, priority)
            VALUES (?, 'single_sign', 'Single sign', 'IF one sign', 1, 0.1, 1)
            """,
            (disease_id,),
        ).lastrowid
        self.connection.execute(
            """
            INSERT INTO rule_conditions (rule_id, symptom_id, condition_type, weight)
            VALUES (?, ?, 'required', 1)
            """,
            (rule_id, symptom_id),
        )
        self.connection.execute(
            """
            UPDATE rule_conditions SET weight = 0.2 WHERE symptom_id IN
                (SELECT id FROM symptoms WHERE slug IN
                    ('concentric_rings_in_spots', 'yellowing_around_leaf_spots'))
                AND rule_id != ?
            """,
            (rule_id,),
        )
        result = infer_disease(
            self.connection, "tomato",
            ("concentric_rings_in_spots", "yellowing_around_leaf_spots"),
        )
        self.assertEqual(
            [item.slug for item in result.candidates], ["early_blight", "bacterial_wilt"]
        )
        self.assertLess(
            result.candidates[0].match_score, result.candidates[1].match_score
        )


if __name__ == "__main__":
    unittest.main()
