"""Verify the measuring tools with invented numbers whose results are known.

Nothing here measures CropGuard. The cases are generated, so no figure in this
file says anything about real accuracy.
"""

import csv
import hashlib
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from app.services.calibration import (
    FEATURE_COUNT,
    CalibrationError,
    file_sha256,
    read_calibration,
    released_calibration,
)
from app.services.decision_engine import (
    POLICY_VERSION,
    SymptomEvidenceState,
    assess_photo,
    decide,
)
from app.services.image_classifier import (
    CLASS_NAMES,
    MODEL_PATH,
    VIEW_COUNT,
    ImagePrediction,
)
from app.services.image_quality import ImageQuality
from app.services.inference_engine import DiseaseCandidate, InferenceResult
from evaluation.calibrate import build_candidate, fit_temperature
from evaluation.dataset import Case, DatasetError, load_cases
from evaluation.evaluate import build_report, log_test_opening
from evaluation.fusion import check_paired, compare
from evaluation.metrics import (
    calibration_errors,
    class_report,
    group_interval,
    mcnemar,
    wilson_interval,
)
from evaluation.release import check_gates
from evaluation.split import assign_splits
from evaluation.systems import Measured


DISEASES = {"early_blight": 29, "late_blight": 30, "tomato_yellow_leaf_curl_virus": 35}
QUALITY = ImageQuality(1200, 900, 120.0, 50.0, 500.0)


# Each argument changes one independent property of an invented case.
def invented_case(  # pylint: disable=too-many-arguments,too-many-locals
    number: int, label: str, *, photo: str | None = None, rule: str | None = None,
    score: float = 0.95, groups: int = 40, calibration=None,
) -> tuple[Measured, str]:
    """Build one case whose photo and rule answers are chosen by the test."""
    generator = np.random.default_rng(number)
    index = DISEASES.get(photo or label, 30)
    chances = np.full(len(CLASS_NAMES), (1 - score) / (len(CLASS_NAMES) - 1))
    chances[index] = score
    features = generator.normal(0, 0.3, FEATURE_COUNT)
    features[:5] += -2 if label == "not_a_plant" else 2
    slug = next(name for name, place in DISEASES.items() if place == index)
    prediction = ImagePrediction(
        CLASS_NAMES[index], slug, "tomato", slug, score * 100, "disease_predicted", True,
        tuple((CLASS_NAMES[place], float(chances[place] * 100))
              for place in np.argsort(-chances, kind="stable")[:5]),
        VIEW_COUNT, tuple(chances), tuple(features),
    )
    named = rule or (label if label in DISEASES else "early_blight")
    candidate = DiseaseCandidate(1, named, named, 0.8, 3, 3, "high", (), ())
    rules = InferenceResult(
        "matched", "tomato", "Tomato", (), (candidate,), (), "high", ""
    )
    decision = decide(
        assess_photo(prediction, QUALITY, calibration),
        SymptomEvidenceState("clear", (named,)), DISEASES,
    )
    case = Case(
        f"case-{number}", Path("x.png"), "", "tomato", label, ("one", "two"), "", "", ""
    )
    quality = replace(
        QUALITY, brightness=float(generator.uniform(90, 150)),
        sharpness=float(generator.uniform(200, 900)),
    )
    return Measured(case, prediction, quality, rules, decision), f"farm-{number % groups}"


def field_set(per_disease: int = 80, others: int = 120, **options):
    """Build a complete invented dataset."""
    labels = [name for name in DISEASES for _number in range(per_disease)]
    labels += ["not_a_plant"] * others
    pairs = [invented_case(number, label, **options) for number, label in enumerate(labels)]
    return [item for item, _group in pairs], [group for _item, group in pairs]


class MetricTests(unittest.TestCase):
    """Compare each measure with a hand-calculated value."""
    def test_class_measures(self) -> None:
        """Verify precision, recall and F1 with one refusal."""
        report = class_report(["a", "a", "a", "b"], ["a", "b", None, "b"])
        self.assertAlmostEqual(report["a"]["recall"], 1 / 3)
        self.assertEqual(report["a"]["precision"], 1.0)
        self.assertAlmostEqual(report["b"]["precision"], 0.5)
        self.assertAlmostEqual(report["b"]["f1"], 2 / 3)

    def test_calibration_and_intervals(self) -> None:
        """Verify calibration error, intervals and the exact McNemar test."""
        result = calibration_errors([0.95] * 4, [True, True, False, False])
        self.assertAlmostEqual(result["ece"], 0.45)
        self.assertAlmostEqual(result["brier"], (2 * 0.05**2 + 2 * 0.95**2) / 4)
        low, high = wilson_interval(0, 100)
        self.assertAlmostEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.0370, places=3)
        self.assertAlmostEqual(mcnemar([True] * 6, [False] * 6)["p_value"], 0.03125)
        self.assertEqual(mcnemar([True], [True])["p_value"], 1.0)

    def test_interval_needs_enough_farms_and_resamples_whole_farms(self) -> None:
        """Verify many photos from few farms never look like strong evidence."""
        self.assertIsNone(group_interval([True] * 900, ["a", "b", "c"] * 300))
        values = [farm % 2 for farm in range(10) for _photo in range(100)]
        farms = [str(farm) for farm in range(10) for _photo in range(100)]
        low, high = group_interval(values, farms)
        self.assertGreater(high - low, 0.4)


class SplitTests(unittest.TestCase):
    """Verify that related cases stay together and the test split stays sealed."""
    def setUp(self) -> None:
        self.folder = Path(self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        ))
        self.cases = []
        for number in range(60):
            pixels = np.random.default_rng(number).integers(0, 256, (16, 17), np.uint8)
            self.add(number, Image.fromarray(pixels).resize((170, 160)), f"farm-{number // 2}")

    def add(self, number: int, picture: Image.Image, farm: str, device: str = "") -> None:
        """Store one photo and its case."""
        path = self.folder / f"{number}.png"
        picture.save(path)
        self.cases.append(Case(
            f"case-{number}", path, hashlib.sha256(path.read_bytes()).hexdigest(),
            "tomato", "early_blight", (), "", farm, device,
        ))

    def test_farms_and_near_duplicates_never_cross_splits(self) -> None:
        """Verify one farm and a resaved photo stay in one split."""
        with Image.open(self.cases[0].photo) as source:
            self.add(60, source.resize((90, 80)), "farm-unknown")
        result = assign_splits(self.cases, {})
        for number in range(0, 60, 2):
            self.assertEqual(result[f"case-{number}"], result[f"case-{number + 1}"])
        self.assertEqual(result["case-60"], result["case-0"])
        counts = [value[0] for value in result.values()]
        self.assertEqual(set(counts), {"train", "validation", "test"})
        self.assertGreater(counts.count("train"), counts.count("test"))

    def test_existing_assignments_never_change(self) -> None:
        """Verify new cases do not move old ones, and leaking links are excluded."""
        first = assign_splits(self.cases[:40], {})
        second = assign_splits(self.cases, first)
        self.assertTrue(all(second[case] == value for case, value in first.items()))
        train = next(case for case, value in first.items() if value[0] == "train")
        test = next(case for case, value in first.items() if value[0] == "test")
        joined = [
            replace(case, farm_code="same") if case.case_id in {train, test} else case
            for case in self.cases[:40]
        ]
        self.assertEqual(assign_splits(joined, first)[train][0], "excluded")
        self.assertEqual(assign_splits(joined, first)[test][0], "excluded")

    def test_held_out_farm_and_phone_go_to_the_test_split(self) -> None:
        """Verify a whole farm and phone can be kept for the final test."""
        picture = Image.effect_noise((170, 160), 90)
        self.add(61, picture, "farm-new", "Phone X")
        result = assign_splits(
            self.cases, {}, frozenset({"farm-3"}), frozenset({"Phone X"})
        )
        self.assertEqual(result["case-6"][0], "test")
        self.assertEqual(result["case-61"][0], "test")

    def test_changed_or_outside_photo_is_refused(self) -> None:
        """Verify a dataset cannot be altered unnoticed or point elsewhere."""
        row = {
            "case_id": "one", "photo": "0.png", "sha256": self.cases[0].sha256,
            "crop": "tomato", "label": "healthy", "symptoms": "a|b",
            "farmer_code": "", "farm_code": "", "device": "",
        }
        for change, valid in (
            ({}, True), ({"sha256": "0"}, False), ({"photo": "../secret.png"}, False)
        ):
            with (self.folder / "manifest.csv").open("w", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, row)
                writer.writeheader()
                writer.writerow({**row, **change})
            if valid:
                self.assertEqual(load_cases(self.folder)[0].symptoms, ("a", "b"))
            else:
                with self.assertRaises(DatasetError):
                    load_cases(self.folder)

    def test_every_test_opening_is_logged(self) -> None:
        """Verify repeated looks at the test split are counted."""
        self.assertEqual(log_test_opening(self.folder, "first"), 1)
        self.assertEqual(log_test_opening(self.folder, "second"), 2)


class ReleaseTests(unittest.TestCase):
    """Verify that limits activate only with sufficient, passing evidence."""
    def test_small_dataset_cannot_be_calibrated(self) -> None:
        """Verify the current lack of field data keeps Phase 4 closed."""
        with self.assertRaisesRegex(DatasetError, "Not enough field evidence"):
            build_candidate(*field_set(5, 5))

    def test_unreliable_model_cannot_be_calibrated(self) -> None:
        """Verify no limit is produced when the photo model is usually wrong."""
        items, groups = field_set()
        wrong = [
            invented_case(number, item.case.label, photo="late_blight")[0]
            for number, item in enumerate(items)
        ]
        with self.assertRaisesRegex(DatasetError, "not reliable enough"):
            build_candidate(wrong, groups)

    def test_temperature_lowers_overconfident_scores(self) -> None:
        """Verify a model that is right half the time at 95% is cooled down."""
        chances = np.full((100, 38), 0.05 / 37)
        chances[:, 0] = 0.95
        truth = np.array([0] * 50 + [1] * 50)
        self.assertGreater(fit_temperature(chances, truth), 1.5)

    def test_candidate_is_ignored_until_every_gate_passed(self) -> None:
        """Verify unreleased, altered and foreign files never become active."""
        items, groups = field_set()
        candidate = build_candidate(items, groups)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "calibration.json"

            def active(**changes) -> bool:
                path.write_text(json.dumps({**candidate, **changes}), encoding="utf-8")
                found = released_calibration(path, MODEL_PATH, POLICY_VERSION)
                path.unlink()
                return found is not None

            passed = {"one": {"passed": True}}
            released = {"released": True, "release_gates": passed}
            with self.assertLogs("app.services.calibration", "WARNING"):
                self.assertFalse(active())
                self.assertFalse(active(released=True))
                self.assertFalse(active(
                    released=True, release_gates={**passed, "two": {"passed": False}}
                ))
                self.assertFalse(active(**released, model_sha256="0"))
                self.assertFalse(active(**released, policy_version="0"))
            self.assertTrue(active(**released))
            self.assertEqual(candidate["model_sha256"], file_sha256(MODEL_PATH))

            broken = {**candidate, "limits": {**candidate["limits"], "temperature": 0}}
            path.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaises(CalibrationError):
                read_calibration(path)

    def test_released_limits_reject_non_plants(self) -> None:
        """Verify a fitted plant check reaches the decision table."""
        items, groups = field_set()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "calibration.json"
            path.write_text(json.dumps(build_candidate(items, groups)), encoding="utf-8")
            calibration = read_calibration(path)
        other, _group = invented_case(900, "not_a_plant", calibration=calibration)
        plant, _group = invented_case(901, "late_blight", calibration=calibration)
        self.assertEqual(other.decision.photo.reason, "photo_not_plant")
        self.assertEqual(plant.decision.outcome, "agreement")

        checked, groups = field_set(calibration=calibration)
        gates = check_gates(checked, build_report(checked, groups), set(DISEASES))
        self.assertTrue(all(item["passed"] for item in gates.values()), gates)

    def test_gates_fail_without_evidence_and_with_bad_results(self) -> None:
        """Verify missing evidence and accepted non-plants both stop a release."""
        items, groups = field_set(5, 0)
        gates = check_gates(items, build_report(items, groups), set(DISEASES))
        self.assertFalse(gates["enough_cases"]["passed"])
        self.assertFalse(gates["non_plants"]["passed"])
        items, groups = field_set()
        gates = check_gates(items, build_report(items, groups), set(DISEASES))
        self.assertFalse(gates["non_plants"]["passed"])

    def test_report_separates_conflicts_from_answers(self) -> None:
        """Verify a conflict counts as no answer, never as a correct one."""
        items, groups = field_set(20, 0, photo="late_blight")
        report = build_report(items, groups)
        self.assertEqual(report["hybrid_outcomes"]["conflict"]["cases"], 40)
        self.assertAlmostEqual(report["hybrid"]["answered"], 1 / 3)
        self.assertEqual(report["hybrid"]["accuracy_when_answered"], 1.0)
        self.assertEqual(report["rule_engine"]["accuracy"], 1.0)


class FusionTests(unittest.TestCase):
    """Verify that Phase 5 stays closed without evidence of a real gain."""
    def test_too_few_paired_cases_are_refused(self) -> None:
        """Verify fusion cannot be fitted on today's data."""
        items, _groups = field_set(5, 0)
        with self.assertRaisesRegex(DatasetError, "100 paired cases per disease"):
            check_paired([item.case for item in items], list(DISEASES))

    def test_no_gain_means_no_fusion(self) -> None:
        """Verify equal results never justify a more complex system."""
        items, groups = field_set(40, 0)
        report = compare(items, items, groups, {"tomato": list(DISEASES)})
        self.assertEqual(report["gain"], 0.0)
        self.assertFalse(report["fusion_justified"])

    def test_complementary_engines_can_justify_fusion(self) -> None:
        """Verify a gain is found when each engine is right where the other fails."""
        pairs = []
        for number in range(240):
            label = list(DISEASES)[number % 3]
            wrong = list(DISEASES)[(number + 1) % 3]
            if number % 2:
                pairs.append(invented_case(number, label, photo=label, rule=wrong, score=0.99))
            else:
                pairs.append(invented_case(number, label, photo=wrong, rule=label, score=0.4))
        items, groups = [pair[0] for pair in pairs], [pair[1] for pair in pairs]
        report = compare(items, items, groups, {"tomato": list(DISEASES)})
        self.assertGreater(report["gain"], 0.3)
        self.assertTrue(report["fusion_justified"])


if __name__ == "__main__":
    unittest.main()
