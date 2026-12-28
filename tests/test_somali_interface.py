"""Verify that Somali pages are complete and English pages stay unchanged.

The page checks render the same page in both languages. A visible text that is
identical in both is reported as untranslated unless it is a name, a number, a
scientific name or a technical identifier.
"""

import ast
import csv
import gettext
import itertools
import re
import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import numpy as np
from babel.messages.extract import extract_from_dir
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po
from flask_babel import get_domain
from PIL import Image
from werkzeug.security import generate_password_hash

from app import create_app, i18n
from app.database.seed import BASELINE
from app.services.image_classifier import (
    CLASS_NAMES,
    VIEW_COUNT,
    ImageClassifierError,
    ImagePrediction,
    _class_crop,
    _display_name,
)
from app.translations_so import SOMALI_TRANSLATIONS
from app.translation_review import build_reviewed_catalog
from tests.support import LATE_BLIGHT_PREDICTION, FlaskTestCase


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "translations" / "so" / "LC_MESSAGES"
PLACEHOLDER = re.compile(r"%\(\w+\)s|%%")

# Wording that the owner approved earlier. Changing it needs a new approval.
APPROVED = {
    "Weighted rule match": "Isku-aadka xeerarka miisaaman",
    "Previous": "kuwii hore",
    "Next": "kuwa xiga",
    "Review your observations": "Dib u eeg waxyaabaha aad aragtay",
}

# Held back until the owner approves the Somali text, so English is correct here.
with (ROOT / "translations" / "somali-owner-approval.csv").open(
    encoding="utf-8-sig", newline=""
) as _source:
    HELD = {
        row["english"]: row["somali_draft"] for row in csv.DictReader(_source)
        if row["group"] == "safety or permission"
    }

OWNER_CONSENT = (
    "Waxaan oggolahay in sawirkan iyo jawaabaha aan ka bixiyey calaamadaha loo "
    "isticmaalo tijaabinta iyo hagaajinta CropGuard, iyadoo aan magacayga lagu "
    "darin. Oggolaanshahan waan kala noqon karaa mar kasta."
)

# Text that is meant to be the same in both languages.
UNCHANGED = re.compile(
    r"[\W\d_]*"                                  # numbers and symbols
    r"|Crop|Guard|CropGuard(?: AI)?|English|Somali|Soomaali|[A-Z]{1,2}"
    r"|(?:farmer|expert|admin)\w*|\w+@example\.test"
    r"|[\W\d]*CG-\d+[\W\d]*"
    r"|cropguard_mobilenetv2\.keras"
    r"|[\w()]+___[\w() ,-]+: [\d.]+%"           # exact model class identifiers
    r"|(?:Alternaria|Phytophthora|Ralstonia|Cercospora|Exserohilum|Puccinia)[\w ]+"
    r"|[/—] .*(?:University|Extension|CABI|EPPO|FAO|Clinic).*"
)

EARLY = ("concentric_rings_in_spots", "dark_lower_leaf_spots")
LATE = ("water_soaked_irregular_lesions", "white_growth_leaf_underside")
EARLY_PHOTO = replace(
    LATE_BLIGHT_PREDICTION, class_label="Tomato___Early_blight",
    display_name="Early Blight", disease_slug="early_blight", view_agreement=VIEW_COUNT,
)
LATE_PHOTO = replace(LATE_BLIGHT_PREDICTION, view_agreement=VIEW_COUNT)


def photo_result(class_label: str, status: str, score: float = 91.0) -> ImagePrediction:
    """Build a photo result that supports no disease."""
    return ImagePrediction(
        class_label, _display_name(class_label), _class_crop(class_label), None,
        score, status, False, ((class_label, score),), VIEW_COUNT,
    )


# One realistic case for each of the seven outcomes: symptoms, photo, blank photo.
OUTCOMES = {
    "agreement": (LATE, LATE_PHOTO, False),
    "photo_supported": (LATE[:1], LATE_PHOTO, False),
    "symptoms_only": (EARLY, None, False),
    "conflict": (EARLY, LATE_PHOTO, False),
    "inconclusive": ((), LATE_PHOTO, False),
    "unsupported": (
        (), photo_result("Corn_(maize)___Common_rust_", "crop_mismatch"), False
    ),
    "unsuitable_photo": (
        (), photo_result("Soybean___healthy", "unsupported_crop", 93.5), True
    ),
}


class VisibleText(HTMLParser):
    """Collect what a person can read or hear, including labels for scripts."""
    READABLE = ("alt", "title", "placeholder", "aria-label")

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs) -> None:
        if tag in {"script", "style"}:
            self.hidden += 1
        for name, value in attrs:
            script_label = name.startswith("data-") and name.endswith(
                ("-label", "-template", "-title", "-description", "-message", "-error")
            )
            if value and (name in self.READABLE or script_label):
                self.found.append(" ".join(value.split()))

    def handle_endtag(self, tag) -> None:
        if tag in {"script", "style"}:
            self.hidden -= 1

    def handle_data(self, data) -> None:
        text = " ".join(data.split())
        if text and not self.hidden:
            self.found.append(text)


def visible(page: str) -> list[str]:
    """Return every readable text of a page."""
    parser = VisibleText()
    parser.feed(page)
    return parser.found


class SomaliTestCase(FlaskTestCase):
    """Provide accounts, languages and page comparison."""
    safety_lines_approved = False

    def setUp(self) -> None:
        super().setUp()
        with self.app.test_request_context():
            # Test applications share one catalog cache; a real server has only one.
            catalogs = get_domain().cache
        catalogs.clear()
        self.addCleanup(catalogs.clear)
        if self.safety_lines_approved:
            self.approve_safety_lines()
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                connection.executemany(
                    "INSERT INTO users (username, email, password_hash, role) "
                    "VALUES (?, ?, ?, ?)",
                    [
                        (name, f"{name}@example.test",
                         generate_password_hash("password-123"), role)
                        for name, role in (
                            ("farmer", "farmer"), ("admin", "admin"), ("expert", "admin")
                        )
                    ],
                )
        self.login("farmer")

    def approve_safety_lines(self, *chosen: str) -> None:
        """Restart as if the owner approved the chosen held lines, or all of them."""
        path = self.temporary_path / "approval.csv"
        with path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(("english", "somali_draft", "group", "before_approval",
                             "status", "correction"))
            writer.writerows(
                (english, somali, "", "",
                 "approved" if english in (chosen or HELD) else "pending", "")
                for english, somali in HELD.items()
            )
        catalog = self.temporary_path / "reviewed"
        build_reviewed_catalog(path, catalog)
        self.app = create_app({
            **{key: self.app.config[key] for key in (
                "TESTING", "SECRET_KEY", "DATABASE", "UPLOAD_FOLDER", "WTF_CSRF_ENABLED",
            )},
            "BABEL_TRANSLATION_DIRECTORIES": f"{ROOT / 'translations'};{catalog}",
        })
        self.client = self.app.test_client()

    def login(self, name: str) -> None:
        """Change the logged-in account."""
        response = self.client.post(
            "/login", data={"email": f"{name}@example.test", "password": "password-123"}
        )
        self.assertEqual(response.status_code, 302)

    def language(self, code: str) -> None:
        """Choose the language the way a user does."""
        self.assertEqual(
            self.client.post("/language", data={"language": code}).status_code, 302
        )

    def page(self, path: str, language: str) -> str:
        """Open a page in one language."""
        self.language(language)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def assert_translated(self, path: str) -> tuple[str, str]:
        """Compare both languages and report every text left in English."""
        english, somali = self.page(path, "en"), self.page(path, "so")
        same = set(visible(english)) & set(visible(somali))
        left = {text for text in same if not UNCHANGED.fullmatch(text)}
        allowed = set() if self.safety_lines_approved else set(HELD)
        self.assertEqual(sorted(left - allowed), [], f"English text left on {path}")
        for text, draft in HELD.items():
            if text in visible(english):
                self.assertIn(draft if self.safety_lines_approved else text, visible(somali))
        if not self.safety_lines_approved:
            self.assertEqual(set(HELD.values()) & set(visible(somali)), set())
        self.assertIn('lang="so"', somali)
        return english, somali

    def diagnose(self, symptoms, prediction=None, blank=False, **fields) -> int:
        """Submit one diagnosis and return its number."""
        data = {"symptoms": list(symptoms), **fields}
        if prediction is not None:
            pixels = np.full((300, 400, 3), 255, np.uint8) if blank else (
                np.random.default_rng(1).integers(0, 256, (300, 400, 3), np.uint8)
            )
            output = BytesIO()
            Image.fromarray(pixels).save(output, "PNG")
            output.seek(0)
            data["crop_image"] = (output, "leaf.png", "image/png")
        effect = {"side_effect": prediction} if isinstance(prediction, Exception) else {
            "return_value": prediction
        }
        with patch("app.blueprints.farmer.routes.predict_crop_image", **effect):
            response = self.client.post(
                "/farmer/crops/tomato", data=data, content_type="multipart/form-data"
            )
        self.assertEqual(response.status_code, 302)
        return int(response.headers["Location"].rsplit("/", 1)[1])


class FarmerResultTests(SomaliTestCase):
    """Verify complete farmer results for every outcome and photo state."""
    def test_all_seven_outcomes_are_complete_in_both_languages(self) -> None:
        """Verify headings, warnings, reasons, signs, scores and buttons."""
        for outcome, (symptoms, prediction, blank) in OUTCOMES.items():
            with self.subTest(outcome=outcome):
                number = self.diagnose(symptoms, prediction, blank)
                english, somali = self.assert_translated(f"/farmer/diagnoses/{number}")
                for page in (english, somali):
                    self.assertIn(f'data-decision="{outcome}"', page)
        for path in ("/farmer/history", "/farmer/dashboard"):
            self.assert_translated(path)

    def test_every_photo_status_is_translated(self) -> None:
        """Verify each status of the AI section, including rare ones."""
        for class_label, status in (
            ("Tomato___healthy", "healthy"),
            ("Tomato___Late_blight", "low_score"),
            ("Apple___Apple_scab", "unsupported_crop"),
            ("Tomato___Leaf_Mold", "unmapped_disease"),
        ):
            with self.subTest(status=status):
                number = self.diagnose(LATE, photo_result(class_label, status))
                self.assert_translated(f"/farmer/diagnoses/{number}")

    def test_every_reason_and_advice_code_is_translated(self) -> None:
        """Verify codes that a normal case rarely reaches, such as calibration."""
        macro = (ROOT / "app/templates/components/decision.html").read_text("utf-8")
        body = macro[macro.index("set reasons"):macro.index("reasons.get")]
        codes = re.findall(r"^\s*'(\w+)': _\(", body, re.M)
        self.assertEqual(len(codes), 22)
        number = self.diagnose(EARLY, LATE_PHOTO)
        for code in codes:
            with closing(sqlite3.connect(self.database_path)) as connection:
                with connection:
                    connection.execute(
                        "UPDATE diagnosis_decisions SET reasons = ?", (f'["{code}"]',)
                    )
            with self.subTest(code=code):
                self.assert_translated(f"/farmer/diagnoses/{number}")

    def test_every_rule_explanation_is_translated(self) -> None:
        """Verify the sentences for one to four selected tomato symptoms."""
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            slugs = [row[0] for row in connection.execute(
                "SELECT s.slug FROM symptoms AS s JOIN crops AS c ON c.id = s.crop_id "
                "WHERE c.slug = 'tomato' ORDER BY s.slug"
            )]
            from app.services.inference_engine import (  # pylint: disable=import-outside-toplevel
                infer_disease,
            )
            sentences = {
                infer_disease(connection, "tomato", chosen).explanation
                for count in range(4)
                for chosen in itertools.combinations(slugs, count)
            }
        self.assertGreater(len(sentences), 20)
        english_words = re.compile(
            r"\b(?:the|and|with|rule|evidence|symptoms?|requires?|disease|score)\b", re.I
        )
        with self.app.test_request_context():
            for sentence in sentences:
                self.assertEqual(i18n.translate_explanation(sentence), sentence)
        with self.app.test_request_context():
            self.set_request_language("so")
            for sentence in sentences:
                somali = i18n.translate_explanation(sentence)
                self.assertIsNone(english_words.search(somali), somali)
                self.assertEqual(
                    re.findall(r"\d+%", sentence), re.findall(r"\d+%", somali)
                )

    def set_request_language(self, code: str) -> None:
        """Choose a language inside a test request."""
        from flask import session  # pylint: disable=import-outside-toplevel
        session["preferred_language"] = code

    def test_saved_diagnosis_with_the_earlier_sentence_is_translated(self) -> None:
        """Verify old records do not mix two languages."""
        old = "Matched symptoms: Plants wilt suddenly. Weighted rule coverage: 78%."
        with self.app.test_request_context():
            self.assertEqual(i18n.translate_explanation(old), old)
        with self.app.test_request_context():
            self.set_request_language("so")
            text = i18n.translate_explanation(old)
        self.assertIn("78%", text)
        self.assertIn(APPROVED["Weighted rule match"], text)
        self.assertNotIn("Plants", text)

    def test_notices_after_submitting_are_translated(self) -> None:
        """Verify a failed analysis and refused photos are explained in Somali."""
        self.language("so")
        with self.assertLogs(self.app.logger, "ERROR"):
            number = self.diagnose(EARLY, ImageClassifierError("no model"))
        page = self.client.get(f"/farmer/diagnoses/{number}").get_data(as_text=True)
        self.assertIn("Sawirka waa la kaydiyey, laakiin falanqaynta", page)
        self.assertNotIn("The photo was saved", page)
        response = self.client.post(
            "/farmer/crops/tomato",
            data={"crop_image": (BytesIO(b"text"), "leaf.png")},
            content_type="multipart/form-data",
        )
        page = response.get_data(as_text=True)
        self.assertIn("Faylka la soo geliyey ma aha sawir", page)
        self.assertNotIn("not a valid", page)

    def test_consent_needs_an_explicit_tick_in_both_languages(self) -> None:
        """Verify the owner's wording is shown unticked and only a tick counts."""
        with (ROOT / "translations" / "somali-owner-approval.csv").open(
            encoding="utf-8-sig", newline=""
        ) as source:
            draft = next(csv.DictReader(source))
        self.assertEqual(draft["english"], i18n.CONSENT_TEXT)
        self.assertEqual(draft["somali_draft"], OWNER_CONSENT)
        original = i18n.gettext

        def approved(text, **values):
            chosen = i18n.CONSENT_TEXT == text and i18n.select_locale() == "so"
            return OWNER_CONSENT if chosen else original(text, **values)

        def permissions() -> int:
            with closing(sqlite3.connect(self.database_path)) as connection:
                return connection.execute(
                    "SELECT COUNT(*) FROM diagnosis_consents"
                ).fetchone()[0]

        with patch("app.i18n.gettext", side_effect=approved):
            for expected, language, wording in (
                (1, "en", i18n.CONSENT_TEXT), (2, "so", OWNER_CONSENT)
            ):
                page = self.page("/farmer/crops/tomato", language)
                self.assertIn(wording, page)
                box = re.search(r'<input[^>]*id="researchConsent"[^>]*>', page).group()
                self.assertNotIn("checked", box)
                self.assertIn('autocomplete="off"', box)
                self.diagnose(EARLY, LATE_PHOTO)
                for value in ("", "no", "on", "true", "YES"):
                    self.diagnose(EARLY, LATE_PHOTO, research_consent=value)
                self.assertEqual(permissions(), expected - 1)
                self.diagnose(EARLY, None, research_consent="yes")
                self.assertEqual(permissions(), expected - 1)
                self.diagnose(EARLY, LATE_PHOTO, research_consent="yes")
                self.assertEqual(permissions(), expected)

    def test_consent_stays_hidden_until_the_owner_approves_it(self) -> None:
        """Verify Somali farmers are never asked with unapproved consent wording."""
        self.assertIn("researchConsent", self.page("/farmer/crops/tomato", "en"))
        self.assertNotIn("researchConsent", self.page("/farmer/crops/tomato", "so"))
        self.assert_translated("/farmer/crops/tomato")


class ApprovedFarmerResultTests(FarmerResultTests):
    """Repeat every farmer check as if all safety lines were approved.

    Then no English may be left, and the consent question must still be hidden.
    """
    safety_lines_approved = True


class HeldSafetyLineTests(SomaliTestCase):
    """Verify what a Somali farmer reads before any approval."""
    def test_conflict_warning_stays_in_english_until_approved(self) -> None:
        """Verify the most important warning is never missing or unapproved."""
        number = self.diagnose(EARLY, LATE_PHOTO)
        page = self.page(f"/farmer/diagnoses/{number}", "so")
        self.assertIn("Do not start a treatment from this result alone.", page)
        self.assertIn("Speak to an adviser first.", page)
        self.assertNotIn("Ha bilaabin daaweyn", page)
        self.assertIn("Sawirka iyo calaamadaha isma waafaqsana", page)

    def test_about_and_disease_guide_follow_the_same_rule(self) -> None:
        """Verify held lines outside the result page."""
        with patch("app.services.image_classifier.image_analysis_available",
                   return_value=True):
            self.assert_translated("/about")
        self.assert_translated("/farmer/diseases/late_blight")


class ExpertReviewTests(SomaliTestCase):
    """Verify the complete review workflow in both languages."""
    def test_review_workflow_is_complete_in_both_languages(self) -> None:
        """Verify empty state, list, form, errors, confirmation and settled case."""
        self.login("admin")
        self.assert_translated("/admin/reviews")
        self.login("farmer")
        self.language("en")
        number = self.diagnose(EARLY, LATE_PHOTO, research_consent="yes")
        path = f"/admin/reviews/{number}"
        for name, language, saved, refused in (
            ("admin", "so", "Dib-u-eegista waa la kaydiyey.", "Hubi dib-u-eegista."),
            ("expert", "en", "Review saved.", "Check the review."),
        ):
            self.login(name)
            _english, somali = self.assert_translated(path)
            for text in (
                "Engegga bakteeriyada", "Gubashada hore", "Gubashada dambe",
                "Fayraska duuduubka caleenta jaallaha ah ee yaanyada",
                "Geed caafimaad qaba", "Cudur ama dhibaato kale", "Dalag kale",
                "Geed maaha", "Lama go&#39;aamin karo", "Sawirka oo keliya",
                "Booqasho beereed", "Baaritaan shaybaar",
            ):
                self.assertIn(text, somali)
            self.language(language)
            for label, expected in (("wrong", refused), ("early_blight", saved)):
                response = self.client.post(
                    path, data={"label": label, "method": "photo"}, follow_redirects=True
                )
                self.assertIn(expected, response.get_data(as_text=True))
        _english, somali = self.assert_translated("/admin/reviews")
        self.assertIn("Gubashada hore: 1", somali)
        for page in (f"/admin/diagnoses/{number}", "/admin/reports"):
            self.assert_translated(page)

    def test_stored_values_do_not_depend_on_the_language(self) -> None:
        """Verify a Somali reviewer saves the same data as an English one."""
        number = self.diagnose(EARLY, LATE_PHOTO, research_consent="yes")
        self.login("admin")
        self.language("so")
        self.client.post(
            f"/admin/reviews/{number}", data={"label": "not_a_plant", "method": "lab_test"}
        )
        with closing(sqlite3.connect(self.database_path)) as connection:
            stored = connection.execute(
                "SELECT label, method FROM diagnosis_reviews"
            ).fetchall()
        self.assertEqual(stored, [("not_a_plant", "lab_test")])


class CatalogTests(unittest.TestCase):
    """Verify the Somali catalog itself."""
    @classmethod
    def setUpClass(cls) -> None:
        with (CATALOG / "messages.po").open("rb") as source:
            cls.catalog = read_po(source, locale="so", abort_invalid=True)
        with (CATALOG / "messages.mo").open("rb") as source:
            cls.compiled = gettext.GNUTranslations(source)

    def known(self, text: str) -> bool:
        """Tell whether the application can show a text in Somali."""
        return text in SOMALI_TRANSLATIONS or bool(
            text in self.catalog and self.catalog[text].string
            and not self.catalog[text].fuzzy
        )

    def test_every_interface_text_has_somali(self) -> None:
        """Verify all marked texts in templates and Python code."""
        found = {
            message[3] if isinstance(message[3], str) else message[3][0]
            for message in (
                (name, line, context, text)
                for name, line, text, _comments, context in extract_from_dir(
                    ROOT / "app",
                    method_map=[("**.py", "python"), ("**/templates/**.html", "jinja2")],
                )
            )
        }
        self.assertGreater(len(found), 500)
        self.assertEqual({text for text in found if not self.known(text)}, set(HELD))

    def test_farmer_facing_notices_have_somali(self) -> None:
        """Verify notices and upload errors that code builds without a marker."""
        files = {
            "app/blueprints/farmer/routes.py": "flash",
            "app/blueprints/auth/routes.py": "flash",
            "app/services/upload_service.py": "UploadValidationError",
        }
        texts = set()
        for name, function in files.items():
            tree = ast.parse((ROOT / name).read_text(encoding="utf-8"))
            texts |= {
                node.args[0].value for node in ast.walk(tree)
                if isinstance(node, ast.Call) and node.args
                and isinstance(node.args[0], ast.Constant)
                and (
                    getattr(node.func, "id", "") == function
                    or ast.unparse(node.func) == "errors.append"
                )
            }
        self.assertGreater(len(texts), 9)
        self.assertEqual(sorted(text for text in texts if not self.known(text)), [])

    def test_knowledge_base_and_model_names_have_somali(self) -> None:
        """Verify all seeded content and every name the image model can return."""
        texts = {row[2] for row in BASELINE.diseases} | {
            text for row in BASELINE.diseases for text in row[4:6]
        }
        texts |= {text for row in BASELINE.symptoms for text in row[2:4]}
        texts |= {text for row in BASELINE.rules for text in row[2:4]}
        texts |= {row[2] for row in BASELINE.treatments}
        texts |= {_display_name(label) for label in CLASS_NAMES}
        texts |= {"maize", "tomato", "High", "Moderate", "Low"}
        self.assertEqual(sorted(text for text in texts if not self.known(text)), [])

    def test_approved_terms_and_placeholders_are_kept(self) -> None:
        """Verify approved wording, equal placeholders and a current compiled file."""
        for english, somali in APPROVED.items():
            self.assertEqual(self.compiled.gettext(english), somali)
        for message in self.catalog:
            if message.id and message.string:
                self.assertEqual(
                    sorted(PLACEHOLDER.findall(message.id)),
                    sorted(PLACEHOLDER.findall(message.string)),
                    message.id,
                )
        fresh = BytesIO()
        write_mo(fresh, self.catalog)
        fresh.seek(0)
        # pylint: disable=protected-access
        self.assertEqual(
            gettext.GNUTranslations(fresh)._catalog, self.compiled._catalog
        )


if __name__ == "__main__":
    unittest.main()
