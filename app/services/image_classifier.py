
"""TensorFlow image classification service for CropGuard."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


INPUT_SIZE = (224, 224)
EXPECTED_CLASSES = 38
CONFIDENCE_THRESHOLD = 70.0

SUPPORTED_CROPS = {"maize", "tomato"}

MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "cropguard_mobilenetv2.keras"
)

CLASS_NAMES = (
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___Healthy",
    "Blueberry___Healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___Healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___Healthy",
    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Grape___Healthy",
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot",
    "Peach___Healthy",
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___Healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___Healthy",
    "Raspberry___Healthy",
    "Soybean___Healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___Healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___Healthy",
)

# Only map diseases already present in the original seeded knowledge base.
CLASS_TO_DISEASE_SLUG = {
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot":
        "gray_leaf_spot",
    "Corn_(maize)___Common_rust_": "common_rust",
    "Corn_(maize)___Northern_Leaf_Blight": "northern_leaf_blight",
    "Tomato___Early_blight": "early_blight",
    "Tomato___Late_blight": "late_blight",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus":
        "tomato_yellow_leaf_curl_virus",
}

HEALTHY_CLASSES = {
    "Corn_(maize)___Healthy",
    "Tomato___Healthy",
}


class ImageClassifierError(RuntimeError):
    """Raised when the image classifier cannot load or process a prediction."""


@dataclass(frozen=True)
class ImagePrediction:
    """Represent one image prediction and its model scores."""

    class_label: str
    display_name: str
    predicted_crop: str | None
    disease_slug: str | None
    score_percent: float
    status: str
    accepted: bool


def _display_name(class_label: str) -> str:
    """Convert a dataset class label into a readable disease name."""

    if class_label == (
        "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot"
    ):
        return "Cercospora Leaf Spot (Gray Leaf Spot)"

    if class_label == "Tomato___Spider_mites Two-spotted_spider_mite":
        return "Spider Mites (Two-Spotted Spider Mite)"

    if "___" not in class_label:
        return class_label

    name = class_label.split("___", 1)[1]
    return name.replace("_", " ").strip().title()


def _class_crop(class_label: str) -> str | None:
    """Identify the crop represented by a model class."""

    if class_label.startswith("Corn_(maize)___"):
        return "maize"

    if class_label.startswith("Tomato___"):
        return "tomato"

    return None


@lru_cache(maxsize=2)
def _load_model_cached(model_path: str):
    """Load the trained model once and reuse it."""

    path = Path(model_path)

    if not path.is_file():
        raise ImageClassifierError(
            f"CropGuard model file was not found: {path}"
        )

    try:
        import tensorflow as tf  # pylint: disable=import-outside-toplevel

        model = tf.keras.models.load_model(  # pylint: disable=no-member
            str(path),
            compile=False,
        )

    except ImportError as error:
        raise ImageClassifierError(
            "TensorFlow is not installed in the active Python environment."
        ) from error

    except Exception as error:
        raise ImageClassifierError(
            f"Could not load the CropGuard image model: {error}"
        ) from error

    if model.input_shape != (None, 224, 224, 3):
        raise ImageClassifierError(
            f"Unexpected model input shape: {model.input_shape}"
        )

    if model.output_shape != (None, EXPECTED_CLASSES):
        raise ImageClassifierError(
            f"Unexpected model output shape: {model.output_shape}"
        )

    return model


def _process_image(image_path: str | Path) -> np.ndarray:
    """Open, normalize, resize and convert an image into a model array."""

    try:
        with Image.open(image_path) as source:
            image = ImageOps.exif_transpose(source)

            if "A" in image.getbands():
                rgba_image = image.convert("RGBA")
                background = Image.new(
                    "RGBA",
                    rgba_image.size,
                    (255, 255, 255, 255),
                )
                image = Image.alpha_composite(
                    background,
                    rgba_image,
                ).convert("RGB")
            else:
                image = image.convert("RGB")

            image = image.resize(INPUT_SIZE)

            return np.asarray(image, dtype=np.float32)

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as error:
        raise ImageClassifierError(
            "The selected image could not be opened or processed."
        ) from error


def _prediction_status(
    class_label: str,
    predicted_crop: str | None,
    disease_slug: str | None,
    selected_crop: str,
    score_percent: float,
) -> str:
    """Determine whether a model prediction is supported."""

    if score_percent < CONFIDENCE_THRESHOLD:
        return "low_score"

    if predicted_crop is None:
        return "unsupported_crop"

    if predicted_crop != selected_crop:
        return "crop_mismatch"

    if class_label in HEALTHY_CLASSES:
        return "healthy"

    if disease_slug is None:
        return "unmapped_disease"

    return "disease_predicted"

def _predict_class(
    model,
    batch: np.ndarray,
) -> tuple[str, float]:
    """Run model inference and return the predicted class and score."""

    try:
        predictions = model([batch], training=False).numpy()

    except Exception as error:
        raise ImageClassifierError(
            "The model could not generate a prediction."
        ) from error

    if predictions.ndim != 2 or predictions.shape[0] != 1:
        raise ImageClassifierError(
            "The model returned an invalid prediction shape."
        )

    if predictions.shape[1] != len(CLASS_NAMES):
        raise ImageClassifierError(
            "The model output does not match the expected disease classes."
        )

    if not np.isfinite(predictions).all():
        raise ImageClassifierError(
            "The model returned invalid prediction values."
        )

    predicted_index = int(np.argmax(predictions[0]))
    class_label = CLASS_NAMES[predicted_index]
    score_percent = round(
        float(predictions[0][predicted_index]) * 100,
        2,
    )

    return class_label, score_percent

def predict_crop_image(
    image_path: str | Path,
    selected_crop: str,
    model_path: str | Path | None = None,
) -> ImagePrediction:
    """Predict a crop disease from an uploaded image."""

    selected_crop = selected_crop.strip().lower()

    if selected_crop not in SUPPORTED_CROPS:
        raise ImageClassifierError(
            "The selected crop is not supported."
        )

    selected_model_path = Path(model_path or MODEL_PATH)

    if not selected_model_path.is_file():
        raise ImageClassifierError(
            "The image classification model was not found."
        )

    model = _load_model_cached(
        str(selected_model_path.resolve())
    )

    image_array = _process_image(image_path)
    batch = np.expand_dims(image_array, axis=0)

    class_label, score_percent = _predict_class(model, batch)
    print(
    f"DEBUG AI: class={class_label}, "
    f"crop={_class_crop(class_label)}, "
    f"score={score_percent}%"
)

    predicted_crop = _class_crop(class_label)
    disease_slug = CLASS_TO_DISEASE_SLUG.get(class_label)

    status = _prediction_status(
        class_label,
        predicted_crop,
        disease_slug,
        selected_crop,
        score_percent,
    )

    accepted = status in {"healthy", "disease_predicted"}

    return ImagePrediction(
        class_label=class_label,
        display_name=_display_name(class_label),
        predicted_crop=predicted_crop,
        disease_slug=disease_slug,
        score_percent=score_percent,
        status=status,
        accepted=accepted,
    )
