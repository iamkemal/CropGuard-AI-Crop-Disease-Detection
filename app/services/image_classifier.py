
"""TensorFlow image classification service for CropGuard."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


INPUT_SIZE = (224, 224)
EXPECTED_CLASSES = 38
CONFIDENCE_THRESHOLD = 70.0

# The model reads each photo in its four rotations, plain and mirrored. Turning a
# photo cannot change the disease, so different answers show that the model is
# unsure. Full agreement is only the absence of that warning, never proof.
VIEW_COUNT = 8

# Recorded with every prediction. Older records keep the name they were saved with.
MODEL_VERSION = "cropguard_mobilenetv2.keras/repeatable-1"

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

# A mapped disease is accepted only while its database record exists and is active,
# so classes whose record still waits for expert review stay unmapped until then.
CLASS_TO_DISEASE_SLUG = {
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot":
        "gray_leaf_spot",
    "Corn_(maize)___Common_rust_": "common_rust",
    "Corn_(maize)___Northern_Leaf_Blight": "northern_leaf_blight",
    "Tomato___Bacterial_spot": "tomato_bacterial_spot",
    "Tomato___Early_blight": "early_blight",
    "Tomato___Late_blight": "late_blight",
    "Tomato___Leaf_Mold": "tomato_leaf_mold",
    "Tomato___Septoria_leaf_spot": "tomato_septoria_leaf_spot",
    "Tomato___Tomato_mosaic_virus": "tomato_mosaic_virus",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus":
        "tomato_yellow_leaf_curl_virus",
}

HEALTHY_CLASSES = {
    "Corn_(maize)___Healthy",
    "Tomato___Healthy",
}


class ImageClassifierError(RuntimeError):
    """Raised when the image classifier cannot load or process a prediction."""


# Flat records keep every recorded model output visible in one place.
@dataclass(frozen=True)
class ImagePrediction:  # pylint: disable=too-many-instance-attributes
    """Represent one image prediction and its model scores."""

    class_label: str
    display_name: str
    predicted_crop: str | None
    disease_slug: str | None
    score_percent: float
    status: str
    accepted: bool
    top_scores: tuple[tuple[str, float], ...] = ()
    view_agreement: int | None = None
    probabilities: tuple[float, ...] = ()
    features: tuple[float, ...] = ()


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


def image_analysis_available() -> bool:
    """Report whether TensorFlow is installed and the model file is present.

    This does not load the model, so pages stay fast. A model that is present but
    cannot be loaded is still reported to the farmer when a photo is submitted.
    """
    return find_spec("tensorflow") is not None and MODEL_PATH.is_file()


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

    return _without_random_layers(model)


def _without_random_layers(model):
    """Skip training-time random layers so one photo always gives one result.

    The saved file stores training=True on these layers, which overrides the
    training=False used for prediction. Only random layers may be skipped: the
    pixel scaling, every other operation and all trained weights must remain.
    """
    operations = [
        operation
        for operation in model.operations
        if type(operation).__name__ != "InputLayer"
    ]
    random_layers = [
        operation
        for operation in operations
        if type(operation).__name__.startswith("Random")
    ]

    if not random_layers:
        return model

    kept_operations = operations[len(random_layers):]

    if operations[:len(random_layers)] != random_layers:
        raise ImageClassifierError(
            "The image model has an unexpected order of random layers."
        )

    import tensorflow as tf  # pylint: disable=import-outside-toplevel

    try:
        repeatable_model = tf.keras.Model(  # pylint: disable=no-member
            random_layers[-1].output,
            model.output,
        )
    except Exception as error:
        raise ImageClassifierError(
            "Could not prepare the image model for repeatable predictions."
        ) from error

    if repeatable_model.operations[1:] != kept_operations:
        raise ImageClassifierError(
            "A required image model step was lost while removing random layers."
        )

    return repeatable_model


@lru_cache(maxsize=2)
def _load_feature_model(model_path: str):
    """Expose the pooled features that a released plant check needs."""
    import tensorflow as tf  # pylint: disable=import-outside-toplevel

    model = _load_model_cached(model_path)
    pooled = [
        operation
        for operation in model.operations
        if type(operation).__name__ == "GlobalAveragePooling2D"
    ]
    if len(pooled) != 1:
        raise ImageClassifierError("The image model has no single pooling step.")
    # Both ends must come from the same graph, so start at the first kept step.
    first_step = next(
        operation
        for operation in model.operations
        if type(operation).__name__ != "InputLayer"
    )
    return tf.keras.Model(  # pylint: disable=no-member
        first_step.input, pooled[0].output
    )


def _photo_views(pixels: np.ndarray) -> np.ndarray:
    """Return the photo, its mirror image, and both in three more rotations."""
    return np.stack([
        view
        for turns in range(4)
        for view in (
            np.rot90(pixels, turns),
            np.fliplr(np.rot90(pixels, turns)),
        )
    ])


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


def _predict_scores(model, batch: np.ndarray) -> np.ndarray:
    """Run model inference and return one checked row of scores per view."""

    try:
        predictions = model(batch, training=False).numpy()

    except Exception as error:
        raise ImageClassifierError(
            "The model could not generate a prediction."
        ) from error

    if predictions.ndim != 2 or predictions.shape[0] != len(batch):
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

    return predictions


def _photo_features(model_path: str, batch: np.ndarray) -> tuple[float, ...]:
    """Return the model's internal description of the unturned photo."""
    try:
        features = _load_feature_model(model_path)(batch, training=False).numpy()
    except ImageClassifierError:
        raise
    except Exception as error:
        raise ImageClassifierError(
            "The model could not describe the photo."
        ) from error
    return tuple(float(value) for value in features[0])


def predict_crop_image(  # pylint: disable=too-many-locals
    image_path: str | Path,
    selected_crop: str,
    model_path: str | Path | None = None,
    include_features: bool = False,
) -> ImagePrediction:
    """Predict a crop disease from an uploaded image.

    The class and score always come from the unturned photo. The other views only
    show whether the model keeps its answer.
    """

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

    resolved_path = str(selected_model_path.resolve())
    model = _load_model_cached(resolved_path)

    batch = _photo_views(_process_image(image_path))
    scores = _predict_scores(model, batch)
    ranking = np.argsort(-scores[0], kind="stable")
    predicted_index = int(ranking[0])
    class_label = CLASS_NAMES[predicted_index]
    score_percent = round(float(scores[0][predicted_index]) * 100, 2)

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
        top_scores=tuple(
            (CLASS_NAMES[index], round(float(scores[0][index]) * 100, 2))
            for index in ranking[:5]
        ),
        view_agreement=int((scores.argmax(axis=1) == predicted_index).sum()),
        probabilities=tuple(float(value) for value in scores[0]),
        features=(
            _photo_features(resolved_path, batch[:1]) if include_features else ()
        ),
    )
