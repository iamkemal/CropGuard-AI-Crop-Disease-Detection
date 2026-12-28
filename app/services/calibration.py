"""Use photo limits fitted to field evidence, only after they passed every gate.

CropGuard ships without a calibration file, so nothing here is active. The
evaluation tools write one after expert-confirmed field cases exist. A file that
is missing, damaged, unreleased, or made for another model or policy is ignored,
and the cautious uncalibrated behaviour stays in place.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.services.image_classifier import ImagePrediction
from app.services.image_quality import ImageQuality


FORMAT_VERSION = 1
FEATURE_COUNT = 1280
LOGGER = logging.getLogger(__name__)


class CalibrationError(ValueError):
    """Raised when a calibration file cannot be trusted."""


# Flat records keep every fitted limit visible in one place.
@dataclass(frozen=True)
class Calibration:  # pylint: disable=too-many-instance-attributes
    """Hold limits fitted on the validation split of the field dataset."""
    temperature: float
    minimum_confidence: float
    minimum_sharpness: float
    minimum_brightness: float
    maximum_brightness: float
    gate_weights: tuple[float, ...]
    gate_bias: float
    gate_minimum: float
    model_sha256: str
    policy_version: str
    released: bool

    def confidence(self, prediction: ImagePrediction) -> float:
        """Rescale the model's own class scores by the fitted temperature."""
        scores = np.log(np.clip(np.asarray(prediction.probabilities), 1e-12, 1.0))
        scaled = scores / self.temperature
        scaled = np.exp(scaled - scaled.max())
        return float(scaled.max() / scaled.sum())

    def is_confident(self, prediction: ImagePrediction) -> bool:
        """Compare the rescaled score with the fitted limit."""
        return self.confidence(prediction) >= self.minimum_confidence

    def plant_score(self, prediction: ImagePrediction) -> float:
        """Score how plant-like the model's internal features are."""
        value = float(
            np.dot(np.asarray(prediction.features), np.asarray(self.gate_weights))
            + self.gate_bias
        )
        return float(1.0 / (1.0 + np.exp(-np.clip(value, -50, 50))))

    def is_plant(self, prediction: ImagePrediction) -> bool:
        """Accept only photos that pass the fitted plant check."""
        return self.plant_score(prediction) >= self.gate_minimum

    def quality_problem(self, quality: ImageQuality) -> str | None:
        """Name the fitted quality limit that a photo fails, if any."""
        if quality.sharpness < self.minimum_sharpness:
            return "photo_blurry"
        if quality.brightness < self.minimum_brightness:
            return "photo_dark"
        if quality.brightness > self.maximum_brightness:
            return "photo_bright"
        return None


def file_sha256(path: str | Path) -> str:
    """Return the checksum that ties a calibration to one exact model file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_calibration(path: str | Path) -> Calibration:
    """Read and strictly validate a calibration file."""
    try:
        content = json.loads(Path(path).read_text(encoding="utf-8"))
        if content["format_version"] != FORMAT_VERSION:
            raise CalibrationError("Unknown calibration format.")
        limits = content["limits"]
        gate = content["plant_gate"]
        gates = content.get("release_gates") or {}
        calibration = Calibration(
            temperature=float(limits["temperature"]),
            minimum_confidence=float(limits["minimum_confidence"]),
            minimum_sharpness=float(limits["minimum_sharpness"]),
            minimum_brightness=float(limits["minimum_brightness"]),
            maximum_brightness=float(limits["maximum_brightness"]),
            gate_weights=tuple(float(value) for value in gate["weights"]),
            gate_bias=float(gate["bias"]),
            gate_minimum=float(gate["minimum"]),
            model_sha256=str(content["model_sha256"]),
            policy_version=str(content["policy_version"]),
            released=(
                content.get("released") is True
                and bool(gates)
                and all(item.get("passed") is True for item in gates.values())
            ),
        )
    except CalibrationError:
        raise
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        raise CalibrationError(f"Unreadable calibration file: {error}") from error
    numbers = (
        calibration.temperature,
        calibration.minimum_confidence,
        calibration.minimum_sharpness,
        calibration.minimum_brightness,
        calibration.maximum_brightness,
        calibration.gate_bias,
        calibration.gate_minimum,
        *calibration.gate_weights,
    )
    if (
        not np.isfinite(numbers).all()
        or calibration.temperature <= 0
        or not 0.5 <= calibration.minimum_confidence <= 1
        or not 0 <= calibration.gate_minimum <= 1
        or len(calibration.gate_weights) != FEATURE_COUNT
    ):
        raise CalibrationError("Calibration values are outside their valid range.")
    return calibration


@lru_cache(maxsize=4)
def _load_released(
    path: str, _modified: int, model_path: str, policy_version: str
) -> Calibration | None:
    try:
        calibration = read_calibration(path)
        if not calibration.released:
            raise CalibrationError("The calibration did not pass every release gate.")
        if calibration.model_sha256 != file_sha256(model_path):
            raise CalibrationError("The calibration belongs to another model file.")
        if calibration.policy_version != policy_version:
            raise CalibrationError("The calibration belongs to another decision policy.")
    except (CalibrationError, OSError) as error:
        LOGGER.warning("Photo calibration ignored: %s", error)
        return None
    return calibration


def released_calibration(
    path: str | Path, model_path: str | Path, policy_version: str
) -> Calibration | None:
    """Return a trusted calibration, or None to keep the cautious default."""
    source = Path(path)
    if not source.is_file():
        return None
    return _load_released(
        str(source.resolve()),
        source.stat().st_mtime_ns,
        str(model_path),
        policy_version,
    )
