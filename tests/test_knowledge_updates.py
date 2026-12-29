"""Verify that new knowledge is added without changing administrator edits."""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from app.database.knowledge_updates import KnowledgeUpdate
from app.database.seed import RULES, TREATMENTS, initialize_database
from app.services.inference_engine import infer_disease


UPDATES_SETTING = "app.database.knowledge_updates.KNOWLEDGE_UPDATES"

LEAF_MOLD_UPDATE = KnowledgeUpdate(
    version=2,
    name="Test update",
    diseases=(
        ("test_leaf_mold", "tomato", "Leaf mold", None, "Description", "Cause"),
        ("early_blight", "tomato", "Replacement name", None, "Changed", "Changed"),
    ),
    symptoms=(
        ("tomato", "test_olive_mold", "Olive-green mold", "Description"),
        ("tomato", "concentric_rings_in_spots", "Replacement label", "Changed"),
    ),
    disease_symptoms=(("test_leaf_mold", "test_olive_mold", 1.0, 1),),
    rules=(
        (
            "test_leaf_mold_rule", "test_leaf_mold", "Leaf mold pattern", "Rule",
            2, 0.25, 50,
            (
                ("test_olive_mold", "required", 1.0),
                ("yellowing_around_leaf_spots", "supporting", 0.5),
            ),
        ),
        (
            "tomato_early_blight", "early_blight", "Replacement rule", "Changed",
            1, 0.0, 1,
            (("concentric_rings_in_spots", "required", 9.0),),
        ),
    ),
    treatments=(
        ("test_leaf_mold", "prevention", "Improve airflow."),
    ),
)

# New links and advice for a disease that every database already has.
EXISTING_DISEASE_UPDATE = KnowledgeUpdate(
    version=2,
    name="More early blight knowledge",
    symptoms=(("tomato", "test_stem_lesions", "Dark stem lesions", "Description"),),
    disease_symptoms=(
        ("early_blight", "test_stem_lesions", 0.7, 1),
        ("early_blight", "tomato_flower_drop", 0.3, 0),
        ("early_blight", "concentric_rings_in_spots", 9.0, 0),
    ),
    treatments=(
        ("early_blight", "treatment", "New treatment advice."),
        ("early_blight", "prevention", "New prevention advice."),
    ),
)

# Version 2 needs a symptom and a disease that only version 3 brings.
LATE_LINK = ("early_blight", "test_late_symptom", 0.6, 0)
LATE_ADVICE = ("test_late_disease", "prevention", "Late advice.")
LATE_RULE = (
    "test_late_rule", "early_blight", "Late pattern", "Rule", 1, 0.25, 50,
    (("test_late_symptom", "required", 1.0),),
)
INCOMPLETE_UPDATE = KnowledgeUpdate(
    version=2,
    name="Needs records that do not exist yet",
    disease_symptoms=(LATE_LINK,),
    rules=(LATE_RULE,),
    treatments=(LATE_ADVICE,),
)
COMPLETING_UPDATE = KnowledgeUpdate(
    version=3,
    name="Adds what version 2 needed",
    diseases=(
        ("test_late_disease", "tomato", "Late disease", None, "Description", "Cause"),
    ),
    symptoms=(("tomato", "test_late_symptom", "Late symptom", "Description"),),
    disease_symptoms=(LATE_LINK,),
    rules=(LATE_RULE,),
    treatments=(LATE_ADVICE,),
)

KNOWLEDGE_TABLES = (
    "crops", "diseases", "symptoms", "disease_symptoms", "rules",
    "rule_conditions", "treatments", "sources", "disease_sources",
)


class KnowledgeUpdateTestCase(unittest.TestCase):
    """Provide an isolated database that can be started with chosen updates."""
    def setUp(self) -> None:
        temporary_directory = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.database_path = Path(temporary_directory) / "test.sqlite3"

    def start_app(self, *updates: KnowledgeUpdate) -> None:
        """Initialize the database as an application start with these updates would."""
        with patch(UPDATES_SETTING, updates):
            initialize_database(self.database_path)

    def execute(self, query: str, values: tuple = ()) -> list[tuple]:
        """Run one statement against the test database and return its rows."""
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                return connection.execute(query, values).fetchall()

    def snapshot(self) -> dict[str, set[tuple]]:
        """Return every knowledge-base row so unwanted changes are visible."""
        return {
            table: set(self.execute(f"SELECT * FROM {table}"))
            for table in KNOWLEDGE_TABLES
        }

    def left_out(self, version: int) -> tuple[list, list]:
        """Return the kept and unmet records stored for one applied update."""
        kept, unmet = self.execute(
            "SELECT kept, unmet FROM knowledge_updates WHERE version = ?", (version,)
        )[0]
        return json.loads(kept), json.loads(unmet)

    def make_existing_database(self) -> None:
        """Build a database that predates version tracking and has admin edits."""
        self.start_app()
        self.execute("DROP TABLE knowledge_updates")
        self.execute(
            "UPDATE diseases SET name = 'Admin name', is_active = 0 "
            "WHERE slug = 'early_blight'"
        )
        self.execute("UPDATE rule_conditions SET weight = 0.8 WHERE weight = 0.5")
        self.execute(
            "UPDATE rules SET minimum_score = 0.6 WHERE code = 'tomato_early_blight'"
        )
        self.execute("DELETE FROM rules WHERE code = 'maize_common_rust'")

    def links(self, disease_slug: str) -> dict[str, tuple[float, int]]:
        """Return the weight and key flag of each symptom linked to a disease."""
        rows = self.execute(
            "SELECT s.slug, ds.weight, ds.is_key FROM disease_symptoms AS ds "
            "JOIN symptoms AS s ON s.id = ds.symptom_id "
            "JOIN diseases AS d ON d.id = ds.disease_id WHERE d.slug = ?",
            (disease_slug,),
        )
        return {slug: (weight, is_key) for slug, weight, is_key in rows}

    def advice(self, disease_slug: str) -> list[str]:
        """Return a disease's recommendations in their display order."""
        rows = self.execute(
            "SELECT t.recommendation FROM treatments AS t "
            "JOIN diseases AS d ON d.id = t.disease_id "
            "WHERE d.slug = ? ORDER BY t.sort_order, t.id",
            (disease_slug,),
        )
        return [row[0] for row in rows]


class KnowledgeUpdateTests(KnowledgeUpdateTestCase):
    """Exercise fresh, existing, edited, and failing databases."""
    def test_fresh_database_gets_original_and_new_knowledge(self) -> None:
        """Verify a new installation receives the baseline and every update."""
        self.start_app(LEAF_MOLD_UPDATE)

        self.assertEqual(self.execute("SELECT COUNT(*) FROM diseases"), [(9,)])
        self.assertEqual(self.execute("SELECT COUNT(*) FROM rules"), [(11,)])
        self.assertEqual(
            self.execute("SELECT version FROM knowledge_updates ORDER BY version"),
            [(1,), (2,)],
        )

    def test_existing_database_is_adopted_without_any_change(self) -> None:
        """Verify edits and deletions survive the first start with this feature."""
        self.make_existing_database()
        before = self.snapshot()

        self.start_app()
        self.start_app()

        self.assertEqual(self.snapshot(), before)

    def test_update_only_adds_rows_to_an_edited_database(self) -> None:
        """Verify new records arrive while every edited row stays identical."""
        self.make_existing_database()
        before = self.snapshot()

        self.start_app(LEAF_MOLD_UPDATE)

        after = self.snapshot()
        added = {table: len(after[table] - before[table]) for table in KNOWLEDGE_TABLES}
        for table in KNOWLEDGE_TABLES:
            self.assertLessEqual(before[table], after[table], table)
        self.assertEqual(
            added,
            {
                "crops": 0, "diseases": 1, "symptoms": 1, "disease_symptoms": 1,
                "rules": 1, "rule_conditions": 2, "treatments": 1,
                "sources": 0, "disease_sources": 0,
            },
        )
        kept, unmet = self.left_out(2)
        self.assertIn(["disease", "early_blight"], kept)
        self.assertIn(["rule", "tomato_early_blight"], kept)
        self.assertEqual(unmet, [])

    def test_existing_disease_receives_new_links_and_advice(self) -> None:
        """Verify additions reach an existing disease without changing its rows."""
        self.make_existing_database()
        self.execute(
            "UPDATE disease_symptoms SET weight = 0.9, is_key = 0 WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'concentric_rings_in_spots')"
        )
        self.execute(
            "UPDATE treatments SET recommendation = 'Admin advice' WHERE disease_id = "
            "(SELECT id FROM diseases WHERE slug = 'early_blight') "
            "AND category = 'treatment'"
        )
        before = self.snapshot()

        self.start_app(EXISTING_DISEASE_UPDATE)

        after = self.snapshot()
        for table in KNOWLEDGE_TABLES:
            self.assertLessEqual(before[table], after[table], table)
        links = self.links("early_blight")
        self.assertEqual(links["test_stem_lesions"], (0.7, 1))
        self.assertEqual(links["tomato_flower_drop"], (0.3, 0))
        self.assertEqual(links["concentric_rings_in_spots"], (0.9, 0))
        advice = self.advice("early_blight")
        self.assertIn("Admin advice", advice)
        self.assertEqual(
            advice[-2:], ["New treatment advice.", "New prevention advice."]
        )
        self.assertEqual(
            self.execute("SELECT name, is_active FROM diseases WHERE slug = 'early_blight'"),
            [("Admin name", 0)],
        )

    def test_fresh_database_receives_the_same_additions(self) -> None:
        """Verify new installations and existing ones end with the same knowledge."""
        self.start_app(EXISTING_DISEASE_UPDATE)

        self.assertEqual(len(self.links("early_blight")), 5)
        self.assertEqual(len(self.advice("early_blight")), 4)

    def test_deleted_or_edited_original_records_are_not_offered_again(self) -> None:
        """Verify a later update cannot restore what an administrator removed."""
        self.make_existing_database()
        original = self.advice("early_blight")
        self.execute(
            "DELETE FROM disease_symptoms WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'yellowing_around_leaf_spots')"
        )
        self.execute("DELETE FROM treatments WHERE recommendation = ?", (original[0],))
        self.execute(
            "UPDATE treatments SET recommendation = 'Admin advice' "
            "WHERE recommendation = ?",
            (original[1],),
        )
        before = self.snapshot()

        self.start_app(
            KnowledgeUpdate(
                version=2,
                name="Repeats original records",
                disease_symptoms=(
                    ("early_blight", "yellowing_around_leaf_spots", 0.5, 0),
                ),
                rules=tuple(rule for rule in RULES if rule[0] == "maize_common_rust"),
                treatments=tuple(row for row in TREATMENTS if row[0] == "early_blight"),
            )
        )

        self.assertEqual(self.snapshot(), before)

    def test_deleted_additions_are_not_restored_by_later_updates(self) -> None:
        """Verify deletions of update records survive restarts and new versions."""
        self.start_app(EXISTING_DISEASE_UPDATE)
        self.execute("DELETE FROM treatments WHERE recommendation LIKE 'New %'")
        self.execute(
            "DELETE FROM disease_symptoms WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'test_stem_lesions')"
        )
        before = self.snapshot()

        self.start_app(
            EXISTING_DISEASE_UPDATE,
            KnowledgeUpdate(
                version=3,
                name="Repeats version 2",
                disease_symptoms=EXISTING_DISEASE_UPDATE.disease_symptoms,
                treatments=EXISTING_DISEASE_UPDATE.treatments,
            ),
        )

        self.assertEqual(self.snapshot(), before)

    def test_link_between_different_crops_is_left_out(self) -> None:
        """Verify an authoring mistake cannot link a maize symptom to a tomato disease."""
        self.start_app()
        before = self.snapshot()

        self.start_app(
            KnowledgeUpdate(
                version=2,
                name="Wrong crop",
                disease_symptoms=(("early_blight", "maize_stunting", 1.0, 0),),
            )
        )

        self.assertEqual(self.snapshot(), before)

    def test_new_rule_can_be_used_for_a_diagnosis(self) -> None:
        """Verify an added disease works in the Rule Engine of an existing database."""
        self.make_existing_database()
        self.start_app(LEAF_MOLD_UPDATE)

        with closing(sqlite3.connect(self.database_path)) as connection:
            result = infer_disease(
                connection,
                "tomato",
                ("test_olive_mold", "yellowing_around_leaf_spots"),
            )

        self.assertEqual(result.candidates[0].slug, "test_leaf_mold")

    def test_update_runs_once_and_respects_later_deletion(self) -> None:
        """Verify a restart does not bring back what an administrator removed."""
        self.start_app(LEAF_MOLD_UPDATE)
        self.execute("DELETE FROM rules WHERE code = 'test_leaf_mold_rule'")
        self.execute("UPDATE symptoms SET label = 'Edited' WHERE slug = 'test_olive_mold'")
        before = self.snapshot()

        self.start_app(LEAF_MOLD_UPDATE)

        self.assertEqual(self.snapshot(), before)

    def test_rule_with_a_missing_symptom_is_left_out_completely(self) -> None:
        """Verify a rule is never added with only some of its conditions."""
        self.start_app()
        self.execute(
            "DELETE FROM rule_conditions WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'yellowing_around_leaf_spots')"
        )
        self.execute(
            "DELETE FROM disease_symptoms WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'yellowing_around_leaf_spots')"
        )
        self.execute("DELETE FROM symptoms WHERE slug = 'yellowing_around_leaf_spots'")

        self.start_app(LEAF_MOLD_UPDATE)

        self.assertEqual(
            self.execute("SELECT COUNT(*) FROM rules WHERE code = 'test_leaf_mold_rule'"),
            [(0,)],
        )

    def test_failed_update_leaves_the_database_unchanged(self) -> None:
        """Verify an invalid update is rolled back and is not marked as applied."""
        self.start_app()
        before = self.snapshot()
        broken = KnowledgeUpdate(
            version=2,
            name="Broken",
            diseases=LEAF_MOLD_UPDATE.diseases[:1],
            treatments=(("test_leaf_mold", "not a category", "Text"),),
        )

        with self.assertRaises(sqlite3.IntegrityError):
            self.start_app(broken)

        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.execute("SELECT version FROM knowledge_updates"), [(1,)])

    def test_version_numbers_must_be_unique_and_increasing(self) -> None:
        """Verify a numbering mistake stops before any record is written."""
        with self.assertRaisesRegex(ValueError, "increasing"):
            self.start_app(LEAF_MOLD_UPDATE, LEAF_MOLD_UPDATE)


class UnmetRecordTests(KnowledgeUpdateTestCase):
    """Verify records that had to wait for something missing."""
    def test_unmet_records_can_be_added_by_a_later_update(self) -> None:
        """Verify a missing requirement does not block a record forever."""
        self.make_existing_database()
        before = self.snapshot()

        self.start_app(INCOMPLETE_UPDATE)

        self.assertEqual(self.snapshot(), before)
        kept, unmet = self.left_out(2)
        self.assertEqual(kept, [])
        self.assertCountEqual(
            unmet,
            [
                ["symptom link", "early_blight", "test_late_symptom"],
                ["rule", "test_late_rule"],
                ["advice", *LATE_ADVICE],
            ],
        )

        # A separate start: version 2 is only known from what the database stored.
        self.start_app(INCOMPLETE_UPDATE, COMPLETING_UPDATE)

        self.assertEqual(self.links("early_blight")["test_late_symptom"], (0.6, 0))
        self.assertEqual(self.advice("test_late_disease"), ["Late advice."])
        self.assertEqual(
            self.execute("SELECT COUNT(*) FROM rules WHERE code = 'test_late_rule'"),
            [(1,)],
        )
        self.assertEqual(self.left_out(3), ([], []))
        for table, rows in self.snapshot().items():
            self.assertLessEqual(before[table], rows, table)

    def test_unmet_records_are_added_when_both_updates_run_together(self) -> None:
        """Verify a new installation ends with the same knowledge."""
        self.start_app(INCOMPLETE_UPDATE, COMPLETING_UPDATE)

        self.assertIn("test_late_symptom", self.links("early_blight"))
        self.assertEqual(self.advice("test_late_disease"), ["Late advice."])

    def test_record_added_after_being_unmet_is_then_protected(self) -> None:
        """Verify deleting a completed record is respected like any other deletion."""
        self.start_app(INCOMPLETE_UPDATE)
        self.start_app(INCOMPLETE_UPDATE, COMPLETING_UPDATE)
        self.execute(
            "DELETE FROM disease_symptoms WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'test_late_symptom')"
        )
        self.execute("DELETE FROM treatments WHERE recommendation = 'Late advice.'")
        self.execute("DELETE FROM rules WHERE code = 'test_late_rule'")
        before = self.snapshot()

        self.start_app(
            INCOMPLETE_UPDATE,
            COMPLETING_UPDATE,
            replace(COMPLETING_UPDATE, version=4, name="Repeats version 3"),
        )

        self.assertEqual(self.snapshot(), before)

    def test_deleted_record_with_a_missing_requirement_stays_protected(self) -> None:
        """Verify deletion wins when the needed symptom was deleted as well."""
        self.start_app(EXISTING_DISEASE_UPDATE)
        self.execute(
            "DELETE FROM disease_symptoms WHERE symptom_id = "
            "(SELECT id FROM symptoms WHERE slug = 'test_stem_lesions')"
        )
        self.execute("DELETE FROM symptoms WHERE slug = 'test_stem_lesions'")
        before = self.snapshot()
        repeated = replace(EXISTING_DISEASE_UPDATE, version=3, name="Repeats version 2")

        self.start_app(EXISTING_DISEASE_UPDATE, repeated)

        self.assertEqual(self.snapshot(), before)
        kept, unmet = self.left_out(3)
        self.assertIn(["symptom", "test_stem_lesions"], kept)
        self.assertIn(["symptom link", "early_blight", "test_stem_lesions"], kept)
        self.assertEqual(unmet, [])


if __name__ == "__main__":
    unittest.main()
