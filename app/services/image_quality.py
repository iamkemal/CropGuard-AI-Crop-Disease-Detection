"""Measure simple photo quality signs without judging what the photo shows.

Two kinds of limit are kept apart:

* The blank and size floors stop pictures that hold almost no detail, such as a
  covered lens. Every one of the 3,020 leaf and ordinary photos measured while
  this was built is well inside the blank floor.
* The warning limits only advise the farmer. They sit near the lowest 2% of
  1,260 public field photos. They are not validated on local photos, so they
  never block a result. Limits fitted to local photos come from calibration.py.

These checks cannot tell a plant from another object.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


MEASURE_SIZE = (512, 512)
BLANK_CONTRAST = 10.0
SMALLEST_SIDE = 64

WARN_BLUR = 90.0
WARN_DARK = 60.0
WARN_BRIGHT = 225.0
WARN_SIDE = 224


@dataclass(frozen=True)
class ImageQuality:
    """Hold the measurements of one photo."""
    width: int
    height: int
    brightness: float
    contrast: float
    sharpness: float

    @property
    def blocking_reason(self) -> str | None:
        """Name why the picture holds too little detail to be analyzed at all."""
        if min(self.width, self.height) < SMALLEST_SIDE:
            return "photo_too_small"
        if self.contrast < BLANK_CONTRAST:
            return "photo_blank"
        return None

    @property
    def warnings(self) -> tuple[str, ...]:
        """List advice for a better photo. These never change a result."""
        checks = (
            ("photo_dark", self.brightness < WARN_DARK),
            ("photo_bright", self.brightness > WARN_BRIGHT),
            ("photo_blurry", self.sharpness < WARN_BLUR),
            ("photo_small", min(self.width, self.height) < WARN_SIDE),
        )
        return tuple(name for name, applies in checks if applies)


def measure_quality(image_path: str | Path) -> ImageQuality:
    """Measure size, brightness, contrast and sharpness of a stored photo."""
    with Image.open(image_path) as source:
        picture = ImageOps.exif_transpose(source)
        width, height = picture.size
        if "A" in picture.getbands():
            picture = picture.convert("RGBA")
            background = Image.new("RGBA", picture.size, (255, 255, 255, 255))
            picture = Image.alpha_composite(background, picture)
        gray = picture.convert("L")
    gray.thumbnail(MEASURE_SIZE)
    pixels = np.asarray(gray, dtype=np.float32)
    sharpness = 0.0
    if min(pixels.shape) >= 3:
        # Variance of the Laplacian: sharp edges give large values.
        edges = (
            4 * pixels[1:-1, 1:-1]
            - pixels[:-2, 1:-1]
            - pixels[2:, 1:-1]
            - pixels[1:-1, :-2]
            - pixels[1:-1, 2:]
        )
        sharpness = float(edges.var())
    return ImageQuality(
        width=width,
        height=height,
        brightness=round(float(pixels.mean()), 2),
        contrast=round(float(pixels.std()), 2),
        sharpness=round(sharpness, 2),
    )
