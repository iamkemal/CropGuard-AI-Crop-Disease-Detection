"""Exercise decisions, consent, reviews and export through the running application."""

import csv
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
from werkzeug.security import generate_password_hash

from app.i18n import CONSENT_TEXT
from app.services.image_classifier import VIEW_COUNT, ImageClassifierError
from app.services.review_service import settle_reviews
from tests.support import LATE_BLIGHT_PREDICTION, FlaskTestCase


EARLY_BLIGHT = ("concentric_rings_in_spots", "dark_lower_leaf_spots")
PREDICTION = replace(
    LATE_BLIGHT_PREDICTION,
    top_scores=(("Tomato___Late_blight", 91.0), ("Tomato___Early_blight", 5.0)),
    view_agreement=VIEW_COUNT,
)


def photo_file(seed: int = 1) -> tuple[BytesIO, str, str]:
    """Create a detailed picture so the blank-photo check passes."""
    pixels = np.random.default_rng(seed).integers(0, 256, (30, 40, 3), np.uint8)
    output = BytesIO()
    Image.fromarray(pixels).resize((400, 300)).save(output, "PNG")
    output.seek(0)
    return output, "leaf.png", "image/png"


class DecisionWorkflowTests(FlaskTestCase):  # pylint: disable=too-many-public-methods
    """Verify the farmer result page, expert reviews and the field export."""
    def setUp(self) -> None:
        super().setUp()
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                connection.executemany(
                    "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
                    [
                        (name, f"{name}@example.test", generate_password_hash("password-123"), role)
                        for name, role in (
                            ("farmer", "farmer"), ("other", "farmer"),
                            ("admin", "admin"), ("expert", "admin"),
                        )
                    ],
                )
        self.login("farmer")

    def login(self, name: str) -> None:
        """Change the logged-in account."""
        response = self.client.post(
            "/login", data={"email": f"{name}@example.test", "password": "password-123"}
        )
        self.assertEqual(response.status_code, 302)

    def query(self, sql: str, values: tuple = ()) -> list[tuple]:
        """Read or change the test database directly."""
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                connection.execute("PRAGMA foreign_keys = ON")
                return connection.execute(sql, values).fetchall()

    def diagnose(self, symptoms=EARLY_BLIGHT, prediction=PREDICTION, **fields) -> int:
        """Submit a diagnosis with a photo and return its number."""
        effect = {"side_effect": prediction} if isinstance(prediction, Exception) else {
            "return_value": prediction
        }
        with patch("app.blueprints.farmer.routes.predict_crop_image", **effect):
            response = self.client.post(
                "/farmer/crops/tomato",
                data={"symptoms": list(symptoms), "crop_image": photo_file(), **fields},
                content_type="multipart/form-data",
            )
        self.assertEqual(response.status_code, 302)
        return int(response.headers["Location"].rsplit("/", 1)[1])

    def page(self, diagnosis_id: int) -> str:
        """Return the farmer's result page."""
        response = self.client.get(f"/farmer/diagnoses/{diagnosis_id}")
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_original_disagreement_is_shown_as_a_conflict(self) -> None:
        """Verify early blight symptoms with a late blight photo have no winner."""
        diagnosis_id = self.diagnose()
        page = self.page(diagnosis_id)
        self.assertIn('data-decision="conflict"', page)
        self.assertIn("No single disease can be named", page)
        self.assertIn("Do not start a treatment", page)
        self.assertIn("data-held-treatment", page)
        self.assertIn("Look for these signs", page)
        self.assertEqual(
            self.query("SELECT outcome, policy_version FROM diagnosis_decisions"),
            [("conflict", "1")],
        )
        self.assertEqual(
            self.query("SELECT rank, class_label FROM diagnosis_image_scores"),
            [(1, "Tomato___Late_blight"), (2, "Tomato___Early_blight")],
        )

    def test_agreement_stays_preliminary(self) -> None:
        """Verify agreement names the disease without calling it confirmed."""
        same = replace(
            PREDICTION, class_label="Tomato___Early_blight", disease_slug="early_blight"
        )
        page = self.page(self.diagnose(prediction=same))
        self.assertIn('data-decision="agreement"', page)
        self.assertIn("Possible: Early Blight", page)
        self.assertIn("not a confirmed diagnosis", page)
        self.assertNotIn("data-held-treatment", page)

    def test_failed_photo_analysis_keeps_the_symptom_result(self) -> None:
        """Verify a missing model never blocks the farmer."""
        with self.assertLogs(self.app.logger, "ERROR"):
            diagnosis_id = self.diagnose(prediction=ImageClassifierError("no model"))
        page = self.page(diagnosis_id)
        self.assertIn('data-decision="symptoms_only"', page)
        self.assertIn("it could not be analyzed", page)

    def test_failed_decision_storage_keeps_the_diagnosis(self) -> None:
        """Verify an error in the new layer returns the earlier result page."""
        with (
            patch(
                "app.blueprints.farmer.routes.make_decision",
                side_effect=sqlite3.OperationalError("locked"),
            ),
            self.assertLogs(self.app.logger, "ERROR"),
        ):
            diagnosis_id = self.diagnose()
        page = self.page(diagnosis_id)
        self.assertNotIn("data-decision=", page)
        self.assertIn("Early Blight", page)

    def test_switch_returns_the_separate_results(self) -> None:
        """Verify the switch hides decisions and stores none, without deleting any."""
        stored = self.diagnose()
        self.app.config["HYBRID_DECISION_ENABLED"] = False
        self.assertNotIn("data-decision=", self.page(stored))
        self.diagnose()
        self.assertEqual(self.query("SELECT COUNT(*) FROM diagnosis_decisions"), [(1,)])

    def test_diagnosis_from_before_the_feature_still_opens(self) -> None:
        """Verify old records without a decision keep working everywhere."""
        diagnosis_id = self.diagnose()
        self.query("DELETE FROM diagnosis_decisions")
        self.assertNotIn("data-decision=", self.page(diagnosis_id))
        self.assertEqual(self.client.get("/farmer/history").status_code, 200)
        self.login("admin")
        for path in (f"/admin/diagnoses/{diagnosis_id}", "/admin/reports"):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_history_and_admin_pages_show_the_decision(self) -> None:
        """Verify the outcome is visible to the farmer and to administrators."""
        diagnosis_id = self.diagnose()
        self.assertIn("Photo and symptoms disagree", self.client.get(
            "/farmer/history").get_data(as_text=True))
        self.login("admin")
        page = self.client.get(f"/admin/diagnoses/{diagnosis_id}").get_data(as_text=True)
        self.assertIn("Tomato___Early_blight: 5.0%", page)
        self.assertIn("same answer in 8 of 8 views", page)
        self.assertIn("Photo and symptom decisions", self.client.get(
            "/admin/reports").get_data(as_text=True))

    def test_somali_page_works_and_does_not_ask_unreadable_consent(self) -> None:
        """Verify Somali users are not asked in English for permission."""
        self.query("UPDATE users SET preferred_language = 'so'")
        self.assertNotIn("researchConsent", self.client.get(
            "/farmer/crops/tomato").get_data(as_text=True))
        diagnosis_id = self.diagnose(research_consent="yes")
        self.assertIn('data-decision="conflict"', self.page(diagnosis_id))
        self.assertEqual(self.query("SELECT * FROM diagnosis_consents"), [])

        somali = "Waad oggoshahay"
        with patch(
            "app.i18n.gettext", side_effect=lambda text, **_values:
            somali if text == CONSENT_TEXT else text,
        ):
            self.assertIn(somali, self.client.get(
                "/farmer/crops/tomato").get_data(as_text=True))
            self.diagnose(research_consent="yes")
        self.assertEqual(self.query("SELECT language FROM diagnosis_consents"), [("so",)])

    def test_consent_is_voluntary_and_can_be_withdrawn_by_the_owner(self) -> None:
        """Verify consent is off by default and only its owner can withdraw it."""
        page = self.client.get("/farmer/crops/tomato").get_data(as_text=True)
        self.assertIn("researchConsent", page)
        box = page[page.index('id="researchConsent"'):]
        self.assertNotIn("checked", box[:box.index(">")])
        self.diagnose()
        self.assertEqual(self.query("SELECT * FROM diagnosis_consents"), [])

        allowed = self.diagnose(research_consent="yes")
        self.login("other")
        self.assertEqual(self.client.post(
            f"/farmer/diagnoses/{allowed}/withdraw-consent").status_code, 404)
        self.login("farmer")
        self.assertIn("Withdraw permission", self.page(allowed))
        self.client.post(f"/farmer/diagnoses/{allowed}/withdraw-consent")
        self.assertEqual(self.query("SELECT * FROM diagnosis_consents"), [])

    def test_deleting_an_account_ends_its_consent(self) -> None:
        """Verify nobody's case stays permitted after they can no longer withdraw."""
        self.diagnose(research_consent="yes")
        farmer_id = self.query("SELECT id FROM users WHERE username = 'farmer'")[0][0]
        self.login("admin")
        self.client.post(f"/admin/users/{farmer_id}/delete")
        self.assertEqual(self.query("SELECT * FROM diagnosis_consents"), [])
        self.assertEqual(self.query("SELECT user_id FROM diagnoses"), [(None,)])

    def test_reviews_are_blind_limited_and_settle_with_two_votes(self) -> None:
        """Verify the review page hides results and two experts settle a case."""
        private = self.diagnose()
        case = self.diagnose(research_consent="yes")
        review = {"label": "early_blight", "method": "photo", "farm_code": "FARM-07"}
        self.assertEqual(self.client.get("/admin/reviews").status_code, 403)
        for number, name in enumerate(("admin", "expert"), 1):
            self.login(name)
            self.assertEqual(self.client.get(f"/admin/reviews/{private}").status_code, 404)
            page = self.client.get(f"/admin/reviews/{case}").get_data(as_text=True)
            for hidden in ("91.0", "Photo and symptoms disagree", "farmer@example.test"):
                self.assertNotIn(hidden, page)
            for bad in ({"label": "common_rust"}, {"method": "guess"},
                        {"farm_code": "0907 123 456"}):
                self.client.post(f"/admin/reviews/{case}", data={**review, **bad})
            self.assertEqual(
                self.query("SELECT COUNT(*) FROM diagnosis_reviews"), [(number - 1,)]
            )
            for _repeat in range(2):
                self.client.post(f"/admin/reviews/{case}", data=review)
            self.assertEqual(
                self.query("SELECT COUNT(*) FROM diagnosis_reviews"), [(number,)]
            )
        listing = self.client.get("/admin/reviews").get_data(as_text=True)
        self.assertIn("Early Blight: 1", listing)
        self.assertIn("not accuracy figures", listing)

    def test_labels_settle_only_with_real_agreement(self) -> None:
        """Verify ties, single votes and uncertain reviews stay open."""
        def votes(*pairs):
            return settle_reviews(
                [{"label": label, "method": method} for label, method in pairs]
            )
        self.assertIsNone(votes(("a", "photo")))
        self.assertIsNone(votes(("a", "photo"), ("b", "photo")))
        self.assertIsNone(votes(("uncertain", "photo"), ("uncertain", "photo")))
        self.assertIsNone(votes(("a", "lab_test"), ("b", "lab_test")))
        self.assertIsNone(
            votes(("a", "photo"), ("a", "photo"), ("b", "photo"), ("b", "photo"))
        )
        self.assertEqual(votes(("a", "photo"), ("b", "photo"), ("a", "field_visit")), "a")
        self.assertEqual(votes(("a", "photo"), ("a", "photo"), ("b", "lab_test")), "b")

    def test_export_contains_only_permitted_settled_cases_without_names(self) -> None:
        """Verify the export leaves out names, accounts, exact times and open cases."""
        self.diagnose()
        settled = self.diagnose(research_consent="yes")
        self.diagnose(research_consent="yes")
        for name in ("admin", "expert"):
            self.login(name)
            self.client.post(
                f"/admin/reviews/{settled}", data={"label": "late_blight", "method": "photo"}
            )
        runner = self.app.test_cli_runner()
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "field"
            result = runner.invoke(args=["export-field-data", str(target)])
            self.assertEqual(result.exit_code, 0, repr(result.exception))
            self.assertIn("Exported 1 settled cases", result.output)
            text = (target / "manifest.csv").read_text(encoding="utf-8")
            rows = list(csv.DictReader(text.splitlines()))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["label"], "late_blight")
            self.assertEqual(rows[0]["symptoms"].split("|"), sorted(EARLY_BLIGHT))
            self.assertTrue(rows[0]["farmer_code"].startswith("farmer-"))
            self.assertNotIn("example.test", text)
            self.assertEqual(len(list((target / "photos").iterdir())), 1)
            again = runner.invoke(args=["export-field-data", str(target)])
            self.assertNotEqual(again.exit_code, 0)
            later = Path(folder) / "later"
            runner.invoke(args=["export-field-data", str(later)])
            self.assertEqual((later / "manifest.csv").read_text(encoding="utf-8"), text)

    def test_inactive_calibration_is_ignored(self) -> None:
        """Verify an unreleased file changes nothing for farmers."""
        path = self.temporary_path / "calibration.json"
        path.write_text(json.dumps({"format_version": 1}), encoding="utf-8")
        self.app.config["CALIBRATION_PATH"] = str(path)
        with self.assertLogs("app.services.calibration", "WARNING"):
            diagnosis_id = self.diagnose()
        self.assertIn('data-decision="conflict"', self.page(diagnosis_id))

    def test_security_headers_are_present(self) -> None:
        """Verify pages cannot be framed by another site."""
        headers = self.client.get("/login").headers
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    def test_new_forms_require_a_csrf_token(self) -> None:
        """Verify another site cannot submit a review or withdraw consent."""
        case = self.diagnose(research_consent="yes")
        self.app.config["WTF_CSRF_ENABLED"] = True
        path = f"/farmer/diagnoses/{case}/withdraw-consent"
        self.assertEqual(self.client.post(path).status_code, 400)
        self.assertEqual(self.client.post(f"/admin/reviews/{case}").status_code, 400)
        self.assertEqual(self.query("SELECT COUNT(*) FROM diagnosis_consents"), [(1,)])


if __name__ == "__main__":
    unittest.main()
