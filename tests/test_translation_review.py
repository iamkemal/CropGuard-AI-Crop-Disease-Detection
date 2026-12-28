"""Verify the owner approval list and the separate catalog of approved lines."""

import csv
from gettext import GNUTranslations
from pathlib import Path

from flask import session
from flask_babel import get_domain, gettext

from app import create_app
from app.i18n import (
    CANDIDATE_TEMPLATE,
    CONSENT_TEXT,
    UNEXPLAINED_TEMPLATE,
    consent_text,
    translate_explanation,
)
from app.services.inference_engine import UNEXPLAINED_SYMPTOMS_EXPLANATION
from app.translation_review import (
    PLACEHOLDER,
    STATUSES,
    TranslationReviewError,
    build_reviewed_catalog,
)
from tests.support import FlaskTestCase


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "translations" / "somali-owner-approval.csv"


class TranslationReviewTests(FlaskTestCase):
    """Verify the review file, its checks and the separate catalog."""
    def rows(self) -> list[dict[str, str]]:
        """Read the delivered review file."""
        with REVIEW.open(encoding="utf-8-sig", newline="") as source:
            return list(csv.DictReader(source))

    def review(self, change, delimiter: str = ",") -> Path:
        """Save a copy of the approval file with chosen decisions."""
        rows = self.rows()
        for row in rows:
            row.update(status="pending", correction="")
        change({row["english"]: row for row in rows})
        path = self.temporary_path / "review.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as target:
            writer = csv.DictWriter(target, rows[0], delimiter=delimiter)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def somali(self, change, *texts: str, delimiter: str = ",") -> list[str]:
        """Return what a Somali user reads after the owner's decisions."""
        target = self.temporary_path / "catalog"
        build_reviewed_catalog(self.review(change, delimiter), target)
        app = create_app({
            **{key: self.app.config[key] for key in ("DATABASE", "UPLOAD_FOLDER")},
            "TESTING": True, "SECRET_KEY": "test-key-not-for-production",
            "BABEL_TRANSLATION_DIRECTORIES": f"{ROOT / 'translations'};{target}",
        })
        with app.test_request_context():
            # Test applications share one catalog cache; a real server has only one.
            catalogs = get_domain().cache
            catalogs.clear()
            self.addCleanup(catalogs.clear)
            session["preferred_language"] = "so"
            return [
                translate_explanation(text) if text.startswith("Matched") else gettext(text)
                for text in texts
            ] + [consent_text()]

    def test_approval_file_is_complete_and_clear(self) -> None:
        """Verify groups, statuses, and what each group shows before approval."""
        rows = self.rows()
        self.assertLessEqual({row["status"] for row in rows}, set(STATUSES))
        behaviour = {
            "consent question": "hidden from Somali farmers",
            "safety or permission": "English is shown",
            "ordinary text": "Somali is shown",
        }
        for row in rows:
            self.assertEqual(row["before_approval"], behaviour[row["group"]])
            self.assertEqual(
                sorted(PLACEHOLDER.findall(row["english"])),
                sorted(PLACEHOLDER.findall(row["somali_draft"])),
            )
        groups = [row["group"] for row in rows]
        self.assertEqual(rows[0]["english"], CONSENT_TEXT)
        self.assertEqual([groups.count(name) for name in behaviour], [1, 16, 189])
        self.assertEqual(groups[1:17], ["safety or permission"] * 16)
        self.assertEqual(UNEXPLAINED_TEMPLATE, UNEXPLAINED_SYMPTOMS_EXPLANATION)
        self.assertLessEqual(
            {CANDIDATE_TEMPLATE, UNEXPLAINED_TEMPLATE}, {row["english"] for row in rows}
        )

    def test_main_catalog_holds_back_exactly_the_unapproved_groups(self) -> None:
        """Verify no safety, permission or consent wording is active by itself."""
        with (ROOT / "translations/so/LC_MESSAGES/messages.mo").open("rb") as source:
            active = GNUTranslations(source)
        for row in self.rows():
            shown = active.gettext(row["english"])
            if row["group"] == "ordinary text":
                self.assertEqual(shown, row["somali_draft"])
            else:
                self.assertEqual(shown, row["english"])
        code = "".join(
            path.read_text(encoding="utf-8") for path in (ROOT / "app").rglob("*.py")
        )
        for row in self.rows()[:17]:
            self.assertNotIn(row["somali_draft"], code)

    def test_each_status_has_its_own_effect(self) -> None:
        """Verify approved, pending and needs-correction for safety and ordinary text."""
        safety = [row["english"] for row in self.rows()[1:17]]

        def decide(rows):
            rows[safety[0]]["status"] = "Approved"
            rows[safety[1]].update(status="approved", correction="Qoraal la saxay")
            rows[safety[2]].update(status="needs-correction", correction="Wali maaha")
            rows["The photo is dark."]["status"] = "needs-correction"
            rows[CANDIDATE_TEMPLATE]["status"] = "approved"

        example = (
            "Matched symptoms: Plants wilt suddenly. This disease explains 1 of 2 "
            "selected symptoms. Weighted rule match: 40%."
        )
        for delimiter in (",", ";"):
            shown = self.somali(
                decide, *safety[:4], "The photo is dark.", "The photo is too small.",
                example, delimiter=delimiter,
            )
            self.assertEqual(shown[0], self.rows()[1]["somali_draft"])
            self.assertEqual(shown[1], "Qoraal la saxay")
            self.assertEqual(shown[2:4], safety[2:4])
            self.assertEqual(shown[4:6], ["The photo is dark.", "Sawirku aad buu u yar yahay."])
            self.assertIn("40%", shown[6])
            self.assertNotIn("Matched", shown[6])
            self.assertIsNone(shown[-1])

    def test_only_approval_shows_the_consent_question(self) -> None:
        """Verify no other status or approval of other lines reveals the question."""
        def approve_all_but_consent(rows):
            for english, row in rows.items():
                row["status"] = "pending" if english == CONSENT_TEXT else "approved"

        self.assertIsNone(self.somali(approve_all_but_consent)[-1])
        self.assertIsNone(self.somali(
            lambda rows: rows[CONSENT_TEXT].update(status="needs-correction")
        )[-1])
        self.assertEqual(
            self.somali(lambda rows: rows[CONSENT_TEXT].update(status="approved"))[-1],
            self.rows()[0]["somali_draft"],
        )

    def test_unclear_or_risky_decisions_are_refused(self) -> None:
        """Verify a wrong status or broken text stops the step and changes nothing."""
        for change in (
            {"status": ""}, {"status": "yes"}, {"status": "change"},
            {"status": "approved", "correction": "Suuragal"},
            {"status": "approved", "somali_draft": ""},
        ):
            path = self.review(
                lambda rows, change=change: rows["Possible: %(disease)s"].update(change)
            )
            with self.assertRaises(TranslationReviewError):
                build_reviewed_catalog(path, self.temporary_path / "catalog")
            self.assertFalse((self.temporary_path / "catalog").exists())
