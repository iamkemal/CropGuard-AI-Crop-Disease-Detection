"""Verify the farmer notice, admin tables, alerts and language selector.

Real widths and overlaps are measured in a browser, because a Python test cannot
see a layout. These tests protect the text and the markup that the layout needs.
"""

import csv
import re

from tests.test_somali_interface import (
    CATALOG,
    HELD,
    OUTCOMES,
    ROOT,
    SomaliTestCase,
    visible,
)


NOTICE = (
    "Preliminary. The photo model and the symptom rules have not been validated "
    "on local farms."
)
OWNER_NOTICE = (
    "Tani waa natiijo hordhac ah. Moodeelka sawirka iyo xeerarka ku salaysan "
    "calaamadaha weli laguma tijaabin lagumana xaqiijin beeraha deegaanka."
)
ADMIN_TABLES = (
    "crops", "diseases", "symptoms", "rules", "treatments", "users", "diagnoses",
)


class FarmerNoticeTests(SomaliTestCase):
    """Verify the one safety line that the owner approved on 28 December 2026."""

    def test_notice_is_shown_once_in_every_outcome(self) -> None:
        """Verify the exact wording, without a missing or doubled notice."""
        self.approve_safety_lines(NOTICE)
        self.login("farmer")
        for outcome, (symptoms, prediction, blank) in OUTCOMES.items():
            with self.subTest(outcome=outcome):
                number = self.diagnose(symptoms, prediction, blank)
                english = self.page(f"/farmer/diagnoses/{number}", "en")
                somali = self.page(f"/farmer/diagnoses/{number}", "so")
                self.assertIn(f'data-decision="{outcome}"', somali)
                self.assertEqual(visible(english).count(NOTICE), 1)
                self.assertEqual(visible(somali).count(OWNER_NOTICE), 1)
                self.assertNotIn(OWNER_NOTICE, english)
                self.assertNotIn(NOTICE, somali)

    def test_no_other_held_line_is_released_with_it(self) -> None:
        """Verify the other safety lines stay English and consent stays hidden."""
        self.approve_safety_lines(NOTICE)
        self.login("farmer")
        others = {text: draft for text, draft in HELD.items() if text != NOTICE}
        self.assertEqual(len(others), 15)
        seen = set()
        for symptoms, prediction, blank in OUTCOMES.values():
            number = self.diagnose(symptoms, prediction, blank)
            english = set(visible(self.page(f"/farmer/diagnoses/{number}", "en")))
            somali = set(visible(self.page(f"/farmer/diagnoses/{number}", "so")))
            self.assertEqual(somali & set(others.values()), set())
            self.assertEqual(english & set(others), somali & set(others))
            seen |= somali & set(others)
        self.assertGreater(len(seen), 2)
        self.assertNotIn("researchConsent", self.page("/farmer/crops/tomato", "so"))

    def test_owner_decision_is_recorded_in_the_approval_file(self) -> None:
        """Verify the approval and the catalog that the application reads."""
        with (ROOT / "translations" / "somali-owner-approval.csv").open(
            encoding="utf-8-sig", newline=""
        ) as source:
            text = source.read()
        rows = list(csv.DictReader(
            text.splitlines(), delimiter=";" if ";" in text.split("\n", 1)[0] else ","
        ))
        row = next(row for row in rows if row["english"] == NOTICE)
        self.assertEqual(row["status"].strip().lower(), "approved")
        self.assertEqual(row["correction"].strip() or row["somali_draft"], OWNER_NOTICE)
        reviewed = ROOT / "translations_reviewed" / "so" / "LC_MESSAGES" / "messages.mo"
        self.assertIn(OWNER_NOTICE.encode(), reviewed.read_bytes())
        self.assertNotIn(OWNER_NOTICE.encode(), (CATALOG / "messages.mo").read_bytes())


class InterfaceMarkupTests(SomaliTestCase):
    """Verify the hooks that keep tables, alerts and the selector usable."""

    def test_action_cells_are_marked_in_both_languages(self) -> None:
        """Verify the layout no longer depends on the English word Actions."""
        styles = (ROOT / "app/static/css/app.css").read_text("utf-8")
        script = (ROOT / "app/static/js/ui.js").read_text("utf-8")
        self.assertNotIn('data-label="Actions"', styles.replace("'", '"'))
        self.assertIn("td[data-actions]", styles)
        self.assertIn('toggleAttribute("data-actions"', script)
        self.login("admin")
        for language, heading in (("en", "Actions"), ("so", "Ficillo")):
            for name in ADMIN_TABLES:
                with self.subTest(page=name, language=language):
                    page = self.page(f"/admin/{name}", language)
                    self.assertIn("data-table", page)
                    self.assertIn('class="table-responsive', page)
                    # The script names an empty heading with the same word.
                    self.assertRegex(page, rf"<th[^>]*>(?:{heading})?</th>")

    def test_language_selector_has_logo_globe_and_label(self) -> None:
        """Verify both headers in both languages."""
        for account in (None, "farmer", "admin"):
            if account is None:
                self.client.post("/logout")
            else:
                self.login(account)
            path = {"farmer": "/farmer/dashboard", "admin": "/admin/dashboard"}.get(account, "/")
            for code, label in (("en", "Select language"), ("so", "Dooro luqadda")):
                with self.subTest(account=account, language=code):
                    page = self.page(path, code)
                    fields = re.findall(
                        r'<span class="language-field">.*?</select>', page, re.S
                    )
                    self.assertEqual(len(fields), 1)
                    field = fields[0]
                    self.assertIn("cropguard-mark.svg", field)
                    self.assertIn('alt=""', field)
                    self.assertIn("<svg", field)
                    number = re.search(r'<select[^>]*id="(\w+)"', field).group(1)
                    self.assertRegex(field, rf'<label[^>]*for="{number}"[^>]*>\s*{label}')
                    self.assertRegex(field, rf'value="{code}"\s+selected')

    def test_logout_message_is_kept_and_uses_the_chosen_language(self) -> None:
        """Verify the alert is announced, can be closed, and ends the session."""
        for code, text, close in (
            ("en", "You have been logged out.", "Dismiss message"),
            ("so", "Waad ka baxday akoonkaaga.", "Xir farriinta"),
        ):
            with self.subTest(language=code):
                self.login("farmer")
                self.language(code)
                page = self.client.post("/logout", follow_redirects=True).get_data(as_text=True)
                self.assertEqual(visible(page).count(text), 1)
                self.assertRegex(page, r'class="alert[^"]*"[^>]*role="(?:status|alert)"')
                self.assertIn(close, visible(page))
                with self.client.session_transaction() as session:
                    self.assertNotIn("user_id", session)
                    self.assertEqual(set(session) - {"csrf_token"}, {"preferred_language"})
                self.assertEqual(self.client.get("/farmer/dashboard").status_code, 302)

    def test_record_status_is_translated(self) -> None:
        """Verify Active and Inactive are not left in English on Somali pages."""
        self.login("admin")
        self.assertIn("Active", visible(self.page("/admin/rules", "en")))
        somali = visible(self.page("/admin/rules", "so"))
        self.assertIn("Shaqaynaya", somali)
        self.assertNotIn("Active", somali)
