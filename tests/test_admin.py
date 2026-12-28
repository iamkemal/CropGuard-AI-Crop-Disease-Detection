"""Exercise administrator permissions and knowledge-base management."""

import sqlite3
import unittest
from contextlib import closing

from werkzeug.security import generate_password_hash

from tests.support import FlaskTestCase


class AdminConsoleTests(FlaskTestCase):
    """Verify administrator access and complete knowledge-base CRUD workflows."""
    def setUp(self) -> None:
        super().setUp()
        self.admin_id = self.create_user("admin@example.test", "admin")
        self.farmer_id = self.create_user("farmer@example.test", "farmer")
        self.login_admin()

    def create_user(self, email: str, role: str) -> int:
        """Insert a test user with a hashed password into the isolated database."""
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        f"Test {role.title()}",
                        email,
                        generate_password_hash("secure-password-123"),
                        role,
                    ),
                )
                return int(cursor.lastrowid)

    def login_admin(self) -> None:
        """Log the test browser in as the seeded administrator."""
        response = self.client.post(
            "/login",
            data={
                "email": "admin@example.test",
                "password": "secure-password-123",
            },
        )
        self.assertEqual(response.status_code, 302)

    def database_row(self, query: str, values: tuple = ()):
        """Read one row from the test database with named-column access."""
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            return connection.execute(query, values).fetchone()

    def database_value(self, query: str, values: tuple = ()):
        """Return the first column of a single test database row, if present."""
        row = self.database_row(query, values)
        return row[0] if row is not None else None

    def crop_id(self, slug: str) -> int:
        """Look up a test crop identifier by its unique slug."""
        return int(self.database_value("SELECT id FROM crops WHERE slug = ?", (slug,)))

    def symptom_id(self, slug: str) -> int:
        """Look up a test symptom identifier by its unique slug."""
        return int(
            self.database_value("SELECT id FROM symptoms WHERE slug = ?", (slug,))
        )

    def disease_id(self, slug: str) -> int:
        """Look up a test disease identifier by its unique slug."""
        return int(
            self.database_value("SELECT id FROM diseases WHERE slug = ?", (slug,))
        )

    def test_all_admin_pages_render(self) -> None:
        """Verify all administrator pages render for an authorized account."""
        paths = (
            "/admin/dashboard",
            "/admin/users",
            "/admin/crops",
            f"/admin/crops/{self.crop_id('maize')}/edit",
            "/admin/diseases",
            "/admin/diseases/new",
            f"/admin/diseases/{self.disease_id('early_blight')}/edit",
            "/admin/symptoms",
            "/admin/symptoms/new",
            f"/admin/symptoms/{self.symptom_id('dark_lower_leaf_spots')}/edit",
            "/admin/rules",
            "/admin/rules/new",
            "/admin/rules/1/edit",
            "/admin/treatments",
            "/admin/treatments/new",
            "/admin/treatments/1/edit",
            "/admin/diagnoses",
            "/admin/reports",
        )
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200, response.data[:500])

    def test_admin_routes_reject_anonymous_and_farmer_accounts(self) -> None:
        """Verify administrator views reject anonymous visitors and farmer accounts."""
        self.client.post("/logout")
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)
        farmer_client = self.app.test_client()
        farmer_client.post(
            "/login",
            data={
                "email": "farmer@example.test",
                "password": "secure-password-123",
            },
        )
        self.assertEqual(farmer_client.get("/admin/dashboard").status_code, 403)
        self.assertEqual(farmer_client.get("/admin/users").status_code, 403)

    def test_crop_can_be_created_and_deleted_but_used_crop_is_protected(self) -> None:
        """Verify crop CRUD preserves crops referenced by knowledge-base records."""
        response = self.client.post(
            "/admin/crops",
            data={
                "slug": "beans",
                "name": "Beans",
                "description": "A test crop.",
                "logo_filename": "maize.svg",
                "is_active": "1",
            },
        )
        self.assertEqual(response.status_code, 302)
        beans_id = int(
            self.database_value("SELECT id FROM crops WHERE slug = 'beans'")
        )
        self.assertEqual(
            self.client.post(f"/admin/crops/{beans_id}/delete").status_code,
            302,
        )
        self.assertIsNone(
            self.database_value("SELECT id FROM crops WHERE id = ?", (beans_id,))
        )

        maize_id = self.crop_id("maize")
        protected_response = self.client.post(
            f"/admin/crops/{maize_id}/delete",
            follow_redirects=True,
        )
        self.assertEqual(protected_response.status_code, 200)
        self.assertIn(b"Deactivate it instead", protected_response.data)
        self.assertIsNotNone(
            self.database_value("SELECT id FROM crops WHERE id = ?", (maize_id,))
        )

    def test_disease_symptom_rule_and_treatment_management(self) -> None:
        """Verify disease, symptom, rule, and recommendation management end to end."""
        tomato_id = self.crop_id("tomato")
        concentric_id = self.symptom_id("concentric_rings_in_spots")
        dark_spot_id = self.symptom_id("dark_lower_leaf_spots")
        response = self.client.post(
            "/admin/diseases/new",
            data={
                "crop_id": str(tomato_id),
                "slug": "tomato_admin_test",
                "name": "Administrative Test Disease",
                "scientific_name": "",
                "description": "A test description.",
                "cause": "A test cause.",
                "is_active": "1",
                "symptom_ids": [str(concentric_id), str(dark_spot_id)],
                "key_symptom_ids": [str(concentric_id)],
            },
        )
        self.assertEqual(response.status_code, 302)
        new_disease_id = self.disease_id("tomato_admin_test")
        self.assertEqual(
            self.database_value(
                "SELECT COUNT(*) FROM disease_symptoms WHERE disease_id = ?",
                (new_disease_id,),
            ),
            2,
        )
        self.assertEqual(
            self.database_value(
                """
                SELECT is_key FROM disease_symptoms
                WHERE disease_id = ? AND symptom_id = ?
                """,
                (new_disease_id, concentric_id),
            ),
            1,
        )

        early_blight_id = self.disease_id("early_blight")
        response = self.client.post(
            "/admin/rules/new",
            data={
                "disease_id": str(early_blight_id),
                "code": "admin_test_early_blight",
                "name": "Admin test rule",
                "description": "IF rings AND spots THEN Early Blight.",
                "minimum_matches": "2",
                "minimum_score": "0.5",
                "priority": "100",
                "required_symptoms": [str(concentric_id)],
                "supporting_symptoms": [str(dark_spot_id)],
                "is_active": "1",
            },
        )
        self.assertEqual(response.status_code, 302)
        rule_row = self.database_row(
            "SELECT id, disease_id FROM rules WHERE code = ?",
            ("admin_test_early_blight",),
        )
        self.assertEqual(rule_row["disease_id"], early_blight_id)
        self.assertEqual(
            self.database_value(
                "SELECT COUNT(*) FROM rule_conditions WHERE rule_id = ?",
                (rule_row["id"],),
            ),
            2,
        )

        maize_symptom_id = self.symptom_id("yellow_streaks_along_veins")
        invalid_rule_response = self.client.post(
            "/admin/rules/new",
            data={
                "disease_id": str(early_blight_id),
                "code": "admin_test_cross_crop",
                "name": "Invalid crop rule",
                "description": "This should not be stored.",
                "minimum_matches": "1",
                "minimum_score": "0.5",
                "priority": "100",
                "required_symptoms": [str(maize_symptom_id)],
            },
            follow_redirects=True,
        )
        self.assertEqual(invalid_rule_response.status_code, 200)
        self.assertIn(b"belonging to the selected crop", invalid_rule_response.data)
        self.assertIsNone(
            self.database_value(
                "SELECT id FROM rules WHERE code = 'admin_test_cross_crop'"
            )
        )

        response = self.client.post(
            "/admin/treatments/new",
            data={
                "disease_id": str(early_blight_id),
                "category": "prevention",
                "recommendation": "Rotate crops and remove infected residue.",
                "sort_order": "3",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.database_value(
                "SELECT COUNT(*) FROM treatments WHERE disease_id = ? AND category = 'prevention'",
                (early_blight_id,),
            ),
            2,
        )

    def test_user_management_deactivates_and_deletes_farmer(self) -> None:
        """Verify administrators can deactivate and remove farmer accounts."""
        response = self.client.post(f"/admin/users/{self.farmer_id}/toggle")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.database_value(
                "SELECT is_active FROM users WHERE id = ?",
                (self.farmer_id,),
            ),
            0,
        )
        response = self.client.post(f"/admin/users/{self.farmer_id}/delete")
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(
            self.database_value("SELECT id FROM users WHERE id = ?", (self.farmer_id,))
        )

    def test_admin_can_review_diagnosis_and_private_image(self) -> None:
        """Verify administrators can review stored diagnosis evidence and images."""
        image_name = "admin-review-test.png"
        self.upload_path.mkdir(parents=True, exist_ok=True)
        (self.upload_path / image_name).write_bytes(b"test image bytes")
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO diagnoses
                        (user_id, crop_id, image_path, outcome,
                         confidence_level, explanation)
                    VALUES (?, ?, ?, 'no_match', 'none', ?)
                    """,
                    (
                        self.farmer_id,
                        self.crop_id("tomato"),
                        image_name,
                        "No stored rule matched.",
                    ),
                )
                diagnosis_id = int(cursor.lastrowid)

        listing = self.client.get("/admin/diagnoses")
        detail = self.client.get(f"/admin/diagnoses/{diagnosis_id}")
        image = self.client.get(f"/admin/diagnoses/{diagnosis_id}/image")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(image.status_code, 200)
        self.assertIn("private", image.headers["Cache-Control"])
        image.close()

    def test_saving_a_rule_unchanged_keeps_its_weights(self) -> None:
        """Verify the rule form does not reset saved symptom weights."""
        rule = dict(
            self.database_row("SELECT * FROM rules WHERE code = 'tomato_early_blight'")
        )
        query = (
            "SELECT group_concat(symptom_id || ':' || condition_type || ':' || weight) "
            "FROM (SELECT * FROM rule_conditions WHERE rule_id = ? ORDER BY symptom_id)"
        )
        before = self.database_value(query, (rule["id"],))
        response = self.client.post(
            f"/admin/rules/{rule['id']}/edit",
            data={
                **{key: str(value) for key, value in rule.items() if key != "id"},
                "required_symptoms": [str(self.symptom_id("concentric_rings_in_spots"))],
                "supporting_symptoms": [
                    str(self.symptom_id("dark_lower_leaf_spots")),
                    str(self.symptom_id("yellowing_around_leaf_spots")),
                ],
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("0.5", before)
        self.assertEqual(self.database_value(query, (rule["id"],)), before)

    def test_rule_weights_can_be_edited_and_are_checked(self) -> None:
        """Verify a weight can be changed in the form and invalid weights are refused."""
        rule = self.database_row("SELECT * FROM rules WHERE code = 'tomato_early_blight'")
        with closing(sqlite3.connect(self.database_path)) as connection:
            conditions = connection.execute(
                "SELECT symptom_id, condition_type FROM rule_conditions WHERE rule_id = ?",
                (rule["id"],),
            ).fetchall()
        changed = conditions[0][0]
        form = {
            **{key: rule[key] for key in (
                "disease_id", "code", "name", "description", "minimum_matches",
                "minimum_score", "priority",
            )},
            "required_symptoms": [row[0] for row in conditions if row[1] == "required"],
            "supporting_symptoms": [row[0] for row in conditions if row[1] != "required"],
        }
        for entered, stored in (("2.5", 2.5), ("nan", 2.5), ("0", 2.5), ("", 2.5)):
            self.client.post(
                f"/admin/rules/{rule['id']}/edit",
                data={**form, f"weight_{changed}": entered},
            )
            self.assertEqual(self.database_value(
                "SELECT weight FROM rule_conditions WHERE rule_id = ? AND symptom_id = ?",
                (rule["id"], changed),
            ), stored)
        page = self.client.get(f"/admin/rules/{rule['id']}/edit").get_data(as_text=True)
        self.assertIn(f'name="weight_{changed}"', page)

    def test_saving_a_disease_keeps_its_symptom_weights(self) -> None:
        """Verify an unchanged disease form does not reset link weights to 1."""
        disease = self.database_row("SELECT * FROM diseases WHERE slug = 'early_blight'")
        query = """
            SELECT group_concat(symptom_id || ':' || weight || ':' || is_key) FROM
            (SELECT * FROM disease_symptoms WHERE disease_id = ? ORDER BY symptom_id)
        """
        before = self.database_value(query, (disease["id"],))
        links = [item.split(":") for item in before.split(",")]
        self.assertTrue(any(weight != "1.0" for _symptom, weight, _key in links))
        response = self.client.post(
            f"/admin/diseases/{disease['id']}/edit",
            data={
                **{key: disease[key] or "" for key in (
                    "crop_id", "slug", "name", "scientific_name", "description", "cause",
                )},
                "symptom_ids": [item[0] for item in links],
                "key_symptom_ids": [item[0] for item in links if item[2] == "1"],
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.database_value(query, (disease["id"],)), before)

    def test_diagnosis_page_shows_the_photo_prediction(self) -> None:
        """Verify administrators can review the stored image-model result."""
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                diagnosis_id = connection.execute(
                    """
                    INSERT INTO diagnoses
                        (user_id, crop_id, outcome, confidence_level, explanation)
                    VALUES (?, ?, 'no_match', 'none', 'Test')
                    """,
                    (self.farmer_id, self.crop_id("tomato")),
                ).lastrowid
                connection.execute(
                    """
                    INSERT INTO diagnosis_image_predictions
                        (diagnosis_id, model_name, model_version, predicted_class,
                         display_name, predicted_crop, disease_slug, score_percent,
                         status, accepted)
                    VALUES (?, 'MobileNetV2', 'test', 'Tomato___Late_blight',
                            'Late Blight', 'tomato', 'late_blight', 91.0,
                            'disease_predicted', 1)
                    """,
                    (diagnosis_id,),
                )
        page = self.client.get(f"/admin/diagnoses/{diagnosis_id}").data
        self.assertIn(b"AI Image Prediction", page)
        self.assertIn(b"91.0%", page)

    def test_rule_with_history_is_deactivated_instead_of_deleted(self) -> None:
        """Verify deleting a rule with diagnosis history preserves its evidence."""
        rule_id = int(
            self.database_value(
                "SELECT id FROM rules WHERE code = 'tomato_early_blight'"
            )
        )
        disease_id = self.disease_id("early_blight")
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO diagnoses
                        (user_id, crop_id, outcome, confidence_level, explanation)
                    VALUES (?, ?, 'matched', 'moderate', ?)
                    """,
                    (
                        self.farmer_id,
                        self.crop_id("tomato"),
                        "Possible early blight.",
                    ),
                )
                diagnosis_id = int(cursor.lastrowid)
                connection.execute(
                    """
                    INSERT INTO diagnosis_candidates
                        (diagnosis_id, disease_id, rank, match_score,
                         confidence_level, matched_rule_codes, explanation)
                    VALUES (?, ?, 1, 0.75, 'moderate', ?, ?)
                    """,
                    (
                        diagnosis_id,
                        disease_id,
                        "tomato_early_blight",
                        "Matched symptoms and weighted coverage.",
                    ),
                )

        response = self.client.post(
            f"/admin/rules/{rule_id}/delete",
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"deactivated to preserve", response.data)
        self.assertEqual(
            self.database_value("SELECT is_active FROM rules WHERE id = ?", (rule_id,)),
            0,
        )
        farmer_client = self.app.test_client()
        farmer_client.post(
            "/login",
            data={
                "email": "farmer@example.test",
                "password": "secure-password-123",
            },
        )
        history_response = farmer_client.get(f"/farmer/diagnoses/{diagnosis_id}")
        self.assertEqual(history_response.status_code, 200)
        self.assertIn(b"Possible early blight.", history_response.data)

    def test_reports_render_database_counts(self) -> None:
        """Verify reports display counts from the seeded test database."""
        response = self.client.get("/admin/reports")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Candidate disease mentions", response.data)
        self.assertIn(b"Maize", response.data)


if __name__ == "__main__":
    unittest.main()
