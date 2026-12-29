"""Load the real image model and verify preprocessing and repeatable results.

These tests need TensorFlow. They are skipped without it, except when
CROPGUARD_REQUIRE_MODEL_TESTS=1, as in CI, where a missing model must fail.
They prove that inference is repeatable and complete, not that it is accurate.
"""

import hashlib
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from app.services import image_classifier
from app.services.decision_engine import assess_photo
from app.services.image_quality import measure_quality


MODEL_SHA256 = "08f285aff6d9e1ab88d4d5b2269f1cc977714003755f8553887edbf8691b325f"
KEPT_STEPS = [
    "TrueDivide",
    "Subtract",
    "Functional",
    "GlobalAveragePooling2D",
    "Dropout",
    "Dense",
]
MODEL_TESTS_REQUIRED = os.environ.get("CROPGUARD_REQUIRE_MODEL_TESTS") == "1"
TENSORFLOW_AVAILABLE = importlib.util.find_spec("tensorflow") is not None


def example_photo() -> np.ndarray:
    """Draw a fixed leaf-like picture so the test needs no licensed photograph."""
    rows, columns = np.mgrid[0:300, 0:400]
    picture = np.zeros((300, 400, 3), dtype=np.uint8)
    picture[..., 0] = 60 + columns // 5
    picture[..., 1] = 110 + rows // 4
    picture[..., 2] = 40
    spots = (rows % 60 - 30) ** 2 + (columns % 80 - 40) ** 2 < 120
    picture[spots] = (90, 60, 30)
    return picture


class ImageAnalysisAvailabilityTests(unittest.TestCase):
    """Verify the availability check without needing TensorFlow itself."""
    def available(self, tensorflow: bool, model_file: bool) -> bool:
        """Run the check with TensorFlow and the model file present or absent."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            model_path = Path(temporary_directory) / "model.keras"
            if model_file:
                model_path.write_bytes(b"model")
            with (
                patch.object(
                    image_classifier, "find_spec", return_value=tensorflow or None
                ),
                patch.object(image_classifier, "MODEL_PATH", model_path),
            ):
                return image_classifier.image_analysis_available()

    def test_both_tensorflow_and_the_model_are_required(self) -> None:
        """Verify all four combinations of the two requirements."""
        self.assertTrue(self.available(tensorflow=True, model_file=True))
        self.assertFalse(self.available(tensorflow=False, model_file=True))
        self.assertFalse(self.available(tensorflow=True, model_file=False))
        self.assertFalse(self.available(tensorflow=False, model_file=False))


@unittest.skipUnless(
    TENSORFLOW_AVAILABLE or MODEL_TESTS_REQUIRED,
    "TensorFlow is not installed",
)
class ImageModelTests(unittest.TestCase):
    """Verify the deployed model file through the application's own functions."""
    @classmethod
    def setUpClass(cls) -> None:
        import tensorflow as tf  # pylint: disable=import-outside-toplevel

        cls.original = tf.keras.models.load_model(  # pylint: disable=no-member
            str(image_classifier.MODEL_PATH),
            compile=False,
        )
        # The test must inspect the exact model that the application predicts with.
        cls.model = image_classifier._load_model_cached(  # pylint: disable=protected-access
            str(image_classifier.MODEL_PATH.resolve())
        )

    def setUp(self) -> None:
        temporary_directory = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.photo_path = Path(temporary_directory) / "leaf.png"
        Image.fromarray(example_photo()).save(self.photo_path)
        self.pixels = image_classifier._process_image(  # pylint: disable=protected-access
            self.photo_path
        )

    def test_model_file_is_the_reviewed_file(self) -> None:
        """Verify the stored model file has not been replaced unnoticed."""
        digest = hashlib.sha256(image_classifier.MODEL_PATH.read_bytes()).hexdigest()
        self.assertEqual(digest, MODEL_SHA256)

    def test_same_photo_gives_the_same_result(self) -> None:
        """Verify ten predictions of one photo are identical."""
        results = {
            image_classifier.predict_crop_image(self.photo_path, "tomato")
            for _ in range(10)
        }
        self.assertEqual(len(results), 1)

    def test_turned_views_and_top_scores_are_recorded(self) -> None:
        """Verify the class comes from the unturned photo and five scores are kept."""
        result = image_classifier.predict_crop_image(
            self.photo_path, "tomato", include_features=True
        )
        views = image_classifier._photo_views(  # pylint: disable=protected-access
            self.pixels
        )
        scores = self.model(views, training=False).numpy()
        winners = scores.argmax(axis=1)

        np.testing.assert_array_equal(views[0], self.pixels)
        self.assertEqual(len({view.tobytes() for view in views}), 8)
        self.assertEqual(result.class_label, image_classifier.CLASS_NAMES[winners[0]])
        self.assertEqual(result.view_agreement, int((winners == winners[0]).sum()))
        self.assertEqual(len(result.top_scores), 5)
        self.assertEqual(result.top_scores[0], (result.class_label, result.score_percent))
        self.assertAlmostEqual(sum(result.probabilities), 1.0, places=4)
        self.assertEqual(len(result.features), 1280)

    def test_empty_pictures_never_support_a_disease(self) -> None:
        """Verify black and white pictures are refused, whatever the model scores."""
        for color in ("black", "white"):
            Image.new("RGB", (400, 300), color).save(self.photo_path)
            for crop in ("maize", "tomato"):
                evidence = assess_photo(
                    image_classifier.predict_crop_image(self.photo_path, crop),
                    measure_quality(self.photo_path),
                )
                self.assertEqual(evidence.state, "unsuitable")

    def test_all_scores_are_identical_between_runs(self) -> None:
        """Verify every class score, not only the first, is repeatable."""
        batch = self.pixels[np.newaxis]
        first = self.model(batch, training=False).numpy()
        for _ in range(9):
            np.testing.assert_array_equal(
                self.model(batch, training=False).numpy(), first
            )

    def test_only_random_layers_are_removed(self) -> None:
        """Verify scaling and every later step remain, in the same order."""
        removed = [type(step).__name__ for step in self.original.operations[1:4]]
        kept = [type(step).__name__ for step in self.model.operations[1:]]

        self.assertEqual(removed, ["RandomFlip", "RandomRotation", "RandomZoom"])
        self.assertEqual(kept, KEPT_STEPS)
        self.assertEqual(
            [step.name for step in self.model.operations[1:]],
            [step.name for step in self.original.operations[4:]],
        )

    def test_trained_weights_are_unchanged(self) -> None:
        """Verify every trained weight equals the value stored in the model file."""
        original_weights = self.original.get_weights()
        weights = self.model.get_weights()

        self.assertEqual(len(weights), len(original_weights))
        for weight, original_weight in zip(weights, original_weights):
            np.testing.assert_array_equal(weight, original_weight)

    def test_photo_is_prepared_as_the_model_expects(self) -> None:
        """Verify size, color order, and the 0-255 range given to the model."""
        self.assertEqual(self.pixels.shape, (224, 224, 3))
        self.assertEqual(self.pixels.dtype, np.float32)
        self.assertGreater(self.pixels.max(), 100)
        self.assertLessEqual(self.pixels.max(), 255)
        self.assertGreater(
            self.pixels[..., 1].mean(), self.pixels[..., 2].mean()
        )

    def test_scaling_inside_the_model_still_runs(self) -> None:
        """Verify scores equal a manual run that scales pixels to -1 to 1."""
        scaled = self.pixels[np.newaxis] / 127.5 - 1.0
        # This nested model was saved with a one-item list as its input structure.
        features = self.original.get_layer("mobilenetv2_1.00_224")(
            [scaled], training=False
        )
        features = features[0] if isinstance(features, list) else features
        pooled = features.numpy().mean(axis=(1, 2))
        kernel, bias = self.original.get_layer("dense").get_weights()
        logits = pooled @ kernel + bias
        expected = np.exp(logits - logits.max())
        expected /= expected.sum()

        actual = self.model(self.pixels[np.newaxis], training=False).numpy()
        np.testing.assert_allclose(actual, expected, atol=1e-4)


    def test_lost_scaling_step_is_refused(self) -> None:
        """Verify the application refuses a model whose required steps are missing."""
        import tensorflow as tf  # pylint: disable=import-outside-toplevel

        class ModelWithoutScaling:  # pylint: disable=too-few-public-methods
            """Imitate a rebuild that dropped the two scaling steps."""
            def __init__(self, operations) -> None:
                self.operations = operations[:1] + operations[3:]

        incomplete = ModelWithoutScaling(self.model.operations)
        keras = tf.keras  # pylint: disable=no-member
        with patch.object(keras, "Model", return_value=incomplete):
            with self.assertRaisesRegex(
                image_classifier.ImageClassifierError, "required image model step"
            ):
                image_classifier._without_random_layers(  # pylint: disable=protected-access
                    self.original
                )


if __name__ == "__main__":
    unittest.main()
