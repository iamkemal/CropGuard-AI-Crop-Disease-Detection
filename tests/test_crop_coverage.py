"""Run every stored disease of both crops through the rules and decision table.

These tests check software behaviour with simulated photo results. They do not
measure whether the image model recognizes a disease on a real plant.
"""

import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.database.seed import initialize_database
from app.services.decision_service import make_decision
from app.services.image_classifier import (
    CLASS_NAMES,
    CLASS_TO_DISEASE_SLUG,
    HEALTHY_CLASSES,
    SUPPORTED_CROPS,
    VIEW_COUNT,
    ImagePrediction,
    _class_crop,
    _display_name,
    _prediction_status,
)
from app.services.image_quality import ImageQuality
from app.services.inference_engine import infer_disease


DOCUMENTS = Path(__file__).resolve().parents[1] / "docs" / "testing"
CROPS = ("tomato", "maize")
GOOD_PHOTO = ImageQuality(1200, 900, 120.0, 50.0, 500.0)
WITHOUT_MODEL_CLASS = {"bacterial_wilt", "maize_streak_virus"}
STATUSES = {
    "Passed", "Failed", "Not tested", "Blocked by field evidence", "Awaiting expert review",
}
ROADMAPS = ("README.md", "tomato-test-roadmap.md", "maize-test-roadmap.md")
FIELDS = {
    "Category", "Objective", "Preconditions", "Test data or evidence", "Steps",
    "Expected result", "Actual result", "Evidence type", "Status", "Priority",
    "Acceptance criteria", "Responsible",
}


class CropCoverageTests(unittest.TestCase):
    """Verify all eight diseases, both healthy classes and wrong-crop photos."""
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        cls.addClassCleanup(cls.folder.cleanup)
        path = Path(cls.folder.name) / "knowledge.sqlite3"
        initialize_database(path)
        cls.connection = sqlite3.connect(path)
        cls.addClassCleanup(cls.connection.close)
        cls.connection.row_factory = sqlite3.Row
        cls.diseases = {
            crop: [row[0] for row in cls.connection.execute(
                "SELECT d.slug FROM diseases AS d JOIN crops AS c ON c.id = d.crop_id "
                "WHERE c.slug = ? ORDER BY d.slug", (crop,)
            )] for crop in CROPS
        }
        cls.model_class = {
            slug: label for label, slug in CLASS_TO_DISEASE_SLUG.items()
        }

    def signs(self, disease: str) -> list[str]:
        """Return the signs of one disease, key signs first."""
        return [row[0] for row in self.connection.execute(
            "SELECT s.slug FROM disease_symptoms AS ds "
            "JOIN symptoms AS s ON s.id = ds.symptom_id "
            "JOIN diseases AS d ON d.id = ds.disease_id "
            "WHERE d.slug = ? ORDER BY ds.is_key DESC, ds.weight DESC, s.slug", (disease,)
        )]

    def outcome(self, crop: str, signs: list[str], label: str | None) -> tuple:
        """Decide one case with a confident simulated photo result."""
        photo = None
        if label is not None:
            # The application ignores a mapped disease that has no active guide.
            slug = CLASS_TO_DISEASE_SLUG.get(label)
            if slug not in self.diseases["tomato"] + self.diseases["maize"]:
                slug = None
            status = _prediction_status(label, _class_crop(label), slug, crop, 95.0)
            photo = ImagePrediction(
                label, _display_name(label), _class_crop(label), slug, 95.0,
                status, status in {"disease_predicted", "healthy"}, view_agreement=VIEW_COUNT,
            )
        decision = make_decision(
            self.connection, infer_disease(self.connection, crop, signs), photo,
            GOOD_PHOTO if photo else None,
        )
        return decision.outcome, decision.disease_slug

    def each_disease(self):
        """Yield every crop and disease as a separate subtest."""
        for crop in CROPS:
            for disease in self.diseases[crop]:
                with self.subTest(crop=crop, disease=disease):
                    yield crop, disease, self.signs(disease)

    def test_coverage_is_four_diseases_per_crop_with_two_known_gaps(self) -> None:
        """Verify the model gaps that the roadmaps describe."""
        for crop in CROPS:
            self.assertEqual(len(self.diseases[crop]), 4)
        stored = set(self.diseases["tomato"] + self.diseases["maize"])
        self.assertEqual(stored - set(self.model_class), WITHOUT_MODEL_CLASS)
        self.assertEqual({_class_crop(name) for name in HEALTHY_CLASSES} & set(CROPS),
                         set(SUPPORTED_CROPS))

    def test_two_or_more_signs_lead_to_the_disease(self) -> None:
        """Verify all signs, and the main sign with each other sign."""
        for crop, disease, signs in self.each_disease():
            for chosen in [signs] + [[signs[0], other] for other in signs[1:]]:
                result = infer_disease(self.connection, crop, chosen)
                self.assertEqual(result.candidates[0].slug, disease, chosen)
                self.assertEqual(self.outcome(crop, chosen, None), ("symptoms_only", disease))

    def test_one_sign_is_not_enough(self) -> None:
        """Verify a single sign never names a disease."""
        for crop, _disease, signs in self.each_disease():
            for sign in signs:
                self.assertEqual(infer_disease(self.connection, crop, [sign]).candidates, ())
                self.assertEqual(self.outcome(crop, [sign], None), ("inconclusive", None))

    def test_photo_with_the_same_disease_agrees(self) -> None:
        """Verify agreement and partial support where the model has a class."""
        for crop, disease, signs in self.each_disease():
            label = self.model_class.get(disease)
            if label is None:
                continue
            self.assertEqual(self.outcome(crop, signs, label), ("agreement", disease))
            self.assertEqual(
                self.outcome(crop, signs[:1], label), ("photo_supported", disease)
            )
            self.assertEqual(self.outcome(crop, [], label), ("inconclusive", None))

    def test_photo_with_another_disease_or_healthy_conflicts(self) -> None:
        """Verify each wrong pair, and the known gap for unlearned diseases."""
        for crop, disease, signs in self.each_disease():
            expected = (
                ("symptoms_only", disease) if disease in WITHOUT_MODEL_CLASS
                else ("conflict", None)
            )
            others = [
                label for slug, label in self.model_class.items()
                if slug in self.diseases[crop] and slug != disease
            ] + [label for label in HEALTHY_CLASSES if _class_crop(label) == crop]
            self.assertGreaterEqual(len(others), 3)
            for label in others:
                self.assertEqual(self.outcome(crop, signs, label), expected, label)

    def test_every_uncovered_class_is_refused(self) -> None:
        """Verify other crops, the wrong crop and diseases without a guide."""
        for crop in CROPS:
            covered = {self.model_class.get(slug) for slug in self.diseases[crop]}
            for label in CLASS_NAMES:
                own_healthy = label in HEALTHY_CLASSES and _class_crop(label) == crop
                with self.subTest(crop=crop, label=label):
                    self.assertEqual(
                        self.outcome(crop, [], label)[0],
                        "inconclusive" if label in covered or own_healthy else "unsupported",
                    )


class RoadmapDocumentTests(unittest.TestCase):
    """Verify that the testing documents match the project and claim no more."""
    def cases(self, name: str) -> dict[str, dict[str, str]]:
        """Return the fields of every test in one document."""
        text = (DOCUMENTS / name).read_text(encoding="utf-8")
        found = {}
        for block in re.split(r"^### (?=(?:SHR|TOM|MAZ)-)", text, flags=re.M)[1:]:
            number, body = block.split("\n", 1)
            self.assertNotIn(number, found)
            body = re.split(r"^#", body, maxsplit=1, flags=re.M)[0]
            found[number] = {
                key: value.strip() for key, value in re.findall(
                    r"^- \*\*([^*]+):\*\*(.*?)(?=^- \*\*|\Z)", body, re.M | re.S
                )
            }
        return found

    def test_test_cases_are_complete_and_use_known_statuses(self) -> None:
        """Verify each test has all fields, a unique ID and honest evidence."""
        seen = set()
        for name in ROADMAPS:
            cases = self.cases(name)
            self.assertGreater(len(cases), 15, name)
            index = {
                row[0]: row[1:] for row in re.findall(
                    r"^\| \[([\w-]+)\]\(#[\w-]+\) \| .* \| (\w+) \| ([\w ]+) \|$",
                    (DOCUMENTS / name).read_text(encoding="utf-8"), re.M,
                )
            }
            self.assertEqual(set(index), set(cases))
            for number, case in cases.items():
                with self.subTest(test=number):
                    self.assertEqual(set(case), FIELDS)
                    self.assertTrue(all(case.values()))
                    self.assertIn(case["Status"], STATUSES)
                    self.assertIn(case["Priority"], {"Critical", "High", "Medium", "Low"})
                    self.assertEqual(index[number], (case["Priority"], case["Status"]))
                    self.assertGreater(len(re.findall(r"^\s*\d+\. ", case["Steps"], re.M)), 1)
                    self.assertNotIn(number, seen)
                    seen.add(number)
                    if case["Status"] == "Passed":
                        self.assertNotIn("None yet", case["Evidence type"])
                        # Software checks can never pass a field or expert test.
                        self.assertNotRegex(case["Category"], "^G")
                        self.assertNotRegex(number, r"-(?:FLD|IMG|EXP)-")

    def test_result_counts_match_the_test_cases(self) -> None:
        """Verify the summary table is counted, not estimated."""
        order = ("Passed", "Failed", "Not tested", "Blocked by field evidence",
                 "Awaiting expert review")
        text = (DOCUMENTS / "README.md").read_text(encoding="utf-8")
        for label, name in zip(("Shared", "Tomato", "Maize"), ROADMAPS):
            found = [case["Status"] for case in self.cases(name).values()]
            numbers = [len(found)] + [found.count(status) for status in order]
            self.assertIn(f"| {label} | " + " | ".join(map(str, numbers)) + " |", text)

    def test_every_failed_test_is_an_open_known_issue(self) -> None:
        """Verify failures stay visible with a severity and a next action."""
        failed = {
            number for name in ROADMAPS
            for number, case in self.cases(name).items() if case["Status"] == "Failed"
        }
        text = (DOCUMENTS / "known-issues.md").read_text(encoding="utf-8")
        issues = [
            [cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in text.splitlines() if re.match(r"\| KI-\d+ \|", line)
        ]
        still_open = {row[2] for row in issues if row[4] == "Open"}
        self.assertEqual(failed, still_open)
        for row in issues:
            self.assertEqual(len(row), 6)
            self.assertTrue(all(row))
            self.assertIn(row[3], {"High", "Medium", "Low"})
            self.assertIn(row[4], {"Open", "Fixed"})
            self.assertIn(f"## {row[0]}", text)

    def test_named_automated_tests_exist(self) -> None:
        """Verify every test function named as evidence is real."""
        code = "\n".join(
            path.read_text(encoding="utf-8")
            for path in Path(__file__).parent.glob("test_*.py")
        )
        for path in DOCUMENTS.glob("*.md"):
            for name in re.findall(r"`(test_\w+)`", path.read_text(encoding="utf-8")):
                self.assertTrue(
                    f"def {name}(" in code or (Path(__file__).parent / f"{name}.py").exists(),
                    f"{path.name}: {name}",
                )


if __name__ == "__main__":
    unittest.main()
