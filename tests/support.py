"""Isolated Flask application fixtures shared by the integration test cases."""

import tempfile
import unittest
from pathlib import Path

from app import create_app
from app.services.image_classifier import ImagePrediction


# Three early blight signs (3 of 5 explained) and two late blight signs (2 of 5).
# Both rules qualify, but only early blight explains at least half.
MIXED_SYMPTOMS = (
    "concentric_rings_in_spots",
    "dark_lower_leaf_spots",
    "yellowing_around_leaf_spots",
    "water_soaked_irregular_lesions",
    "white_growth_leaf_underside",
)

LATE_BLIGHT_PREDICTION = ImagePrediction(
    class_label="Tomato___Late_blight",
    display_name="Late Blight",
    predicted_crop="tomato",
    disease_slug="late_blight",
    score_percent=91.0,
    status="disease_predicted",
    accepted=True,
)


class FlaskTestCase(unittest.TestCase):
    """Give each test its own database, upload directory, and browser client."""

    def setUp(self) -> None:
        """Create temporary application storage and register automatic cleanup."""
        # unittest closes this context after the test, rather than at the end of setUp.
        temporary_directory = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.temporary_path = Path(temporary_directory)
        self.database_path = self.temporary_path / "test.sqlite3"
        self.upload_path = self.temporary_path / "uploads"
        self.app = create_app(
            {
                "TESTING": True,
                # The owner's own approvals must not change test results.
                "BABEL_TRANSLATION_DIRECTORIES": str(
                    Path(__file__).resolve().parents[1] / "translations"
                ),
                "SECRET_KEY": "test-key-not-for-production",
                "DATABASE": str(self.database_path),
                "UPLOAD_FOLDER": str(self.upload_path),
                "WTF_CSRF_ENABLED": False,
            }
        )
        self.client = self.app.test_client()
