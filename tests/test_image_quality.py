"""Verify photo measurements with drawn pictures of known brightness and detail."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from app.services.image_quality import measure_quality


def leaf_picture() -> Image.Image:
    """Draw a detailed, medium-bright picture."""
    rows, columns = np.mgrid[0:600, 0:800]
    pattern = (((rows // 12) + (columns // 12)) % 2 * 110 + 60).astype(np.uint8)
    return Image.fromarray(pattern).convert("RGB")


class ImageQualityTests(unittest.TestCase):
    """Verify each quality sign separately."""
    def measure(self, picture: Image.Image, name: str = "photo.png"):
        """Save and measure one picture."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / name
            picture.save(path)
            return measure_quality(path)

    def test_clear_picture_has_no_warning(self) -> None:
        """Verify a detailed picture passes and keeps its original size."""
        quality = self.measure(leaf_picture())
        self.assertEqual((quality.width, quality.height), (800, 600))
        self.assertEqual(quality.warnings, ())
        self.assertIsNone(quality.blocking_reason)

    def test_black_white_and_transparent_pictures_are_blank(self) -> None:
        """Verify pictures without detail cannot be analyzed."""
        for picture in (
            Image.new("RGB", (400, 300), "black"),
            Image.new("RGB", (400, 300), "white"),
            Image.new("RGBA", (400, 300), (10, 20, 30, 0)),
        ):
            self.assertEqual(self.measure(picture).blocking_reason, "photo_blank")

    def test_blurred_and_dark_pictures_get_warnings(self) -> None:
        """Verify blur and darkness are noticed but do not block."""
        blurred = self.measure(leaf_picture().filter(ImageFilter.GaussianBlur(4)))
        dark = self.measure(leaf_picture().point(lambda value: value // 3))
        self.assertIn("photo_blurry", blurred.warnings)
        self.assertIn("photo_dark", dark.warnings)
        self.assertIsNone(blurred.blocking_reason)
        self.assertIsNone(dark.blocking_reason)

    def test_tiny_picture_is_refused(self) -> None:
        """Verify a very small picture is measured safely and refused."""
        for size in ((1, 1), (40, 400)):
            quality = self.measure(leaf_picture().resize(size))
            self.assertEqual(quality.blocking_reason, "photo_too_small")


if __name__ == "__main__":
    unittest.main()
