"""Verify that only complete, expert-reviewed CSV records become updates."""

import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from app import create_app
from app.database.knowledge_files import (
    DATA_DIRECTORY,
    KnowledgeFileError,
    collect_reviewed,
    read_updates,
    write_update,
)
from app.database.knowledge_updates import KnowledgeUpdate
from app.database.seed import BASELINE


class KnowledgeFileTests(unittest.TestCase):
    """Verify review state, consistency checks and released files."""
    def setUp(self) -> None:
        folder = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.data = Path(folder) / "data"
        shutil.copytree(DATA_DIRECTORY, self.data)
        self.updates = Path(folder) / "updates"
        self.updates.mkdir()

    def mark_reviewed(self, *slugs: str) -> None:
        """Mark records as reviewed in the copied working list."""
        path = self.data / "diseases.csv"
        with path.open(encoding="utf-8-sig", newline="") as source:
            rows = list(csv.DictReader(source))
        for row in rows:
            if row["slug"] in slugs:
                row.update(content_status="reviewed", requires_confirmation="0")
        with path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, rows[0])
            writer.writeheader()
            writer.writerows(rows)

    def test_delivered_records_are_all_still_waiting(self) -> None:
        """Verify none of the 56 unreviewed diseases can reach farmers."""
        records, waiting = collect_reviewed(BASELINE, ())
        self.assertEqual(records["diseases"], [])
        self.assertEqual(len(waiting), 56)

    def test_reviewed_disease_becomes_a_working_update(self) -> None:
        """Verify a reviewed record can be written, read and not offered twice."""
        self.mark_reviewed("tomato_bacterial_spot")
        records, waiting = collect_reviewed(BASELINE, (), self.data)
        self.assertEqual([row[0] for row in records["diseases"]], ["tomato_bacterial_spot"])
        self.assertEqual(len(waiting), 55)
        write_update(records, 2, "Bacterial spot", self.updates)
        updates = read_updates(KnowledgeUpdate, self.updates)
        self.assertEqual(updates[0].version, 2)
        self.assertEqual(collect_reviewed(BASELINE, updates, self.data)[0]["diseases"], [])
        with self.assertRaises(FileExistsError):
            write_update(records, 2, "Again", self.updates)

    def test_identical_and_single_symptom_rules_are_refused(self) -> None:
        """Verify diseases that the engine cannot separate are stopped."""
        self.mark_reviewed("tomato_mosaic_virus", "tomato_tobacco_mosaic_virus")
        with self.assertRaisesRegex(KnowledgeFileError, "could not tell these diseases"):
            collect_reviewed(BASELINE, (), self.data)
        self.mark_reviewed("tomato_septoria_leaf_spot")
        with self.assertRaisesRegex(KnowledgeFileError, "needs at least two symptoms"):
            collect_reviewed(BASELINE, (), self.data)

    def test_command_reports_without_writing(self) -> None:
        """Verify the default command only reports what waits for review."""
        with tempfile.TemporaryDirectory() as folder:
            app = create_app({
                "TESTING": True, "SECRET_KEY": "test-key-not-for-production",
                "DATABASE": str(Path(folder) / "test.sqlite3"),
                "UPLOAD_FOLDER": str(Path(folder) / "uploads"),
            })
            result = app.test_cli_runner().invoke(args=["prepare-knowledge-update"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("No newly reviewed diseases", result.output)


if __name__ == "__main__":
    unittest.main()
