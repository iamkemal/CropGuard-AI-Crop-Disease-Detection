"""Read an exported field dataset and refuse incomplete or changed files."""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path


REFUSE_LABELS = frozenset({"other_disease", "other_crop", "not_a_plant"})
REQUIRED = (
    "case_id", "photo", "sha256", "crop", "label", "symptoms", "farmer_code",
    "farm_code", "device",
)


class DatasetError(ValueError):
    """Raised when a dataset cannot be used for a fair measurement."""


# Flat records mirror the columns of the manifest.
@dataclass(frozen=True)
class Case:  # pylint: disable=too-many-instance-attributes
    """Describe one photo, its symptoms and its settled expert label."""
    case_id: str
    photo: Path
    sha256: str
    crop: str
    label: str
    symptoms: tuple[str, ...]
    farmer_code: str
    farm_code: str
    device: str

    @property
    def should_answer(self) -> bool:
        """Tell whether a named disease or "healthy" could be right."""
        return self.label not in REFUSE_LABELS


def load_cases(folder: Path) -> list[Case]:
    """Read manifest.csv and check that every photo is present and unchanged."""
    root = folder.resolve()
    with (folder / "manifest.csv").open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        missing = set(REQUIRED) - set(reader.fieldnames or ())
        if missing:
            raise DatasetError(f"manifest.csv lacks: {', '.join(sorted(missing))}")
        rows = list(reader)
    cases = []
    for row in rows:
        photo = (root / row["photo"]).resolve()
        if root not in photo.parents or not photo.is_file():
            raise DatasetError(f"Photo missing for {row['case_id']}.")
        if hashlib.sha256(photo.read_bytes()).hexdigest() != row["sha256"]:
            raise DatasetError(f"Photo changed for {row['case_id']}.")
        cases.append(Case(
            case_id=row["case_id"],
            photo=photo,
            sha256=row["sha256"],
            crop=row["crop"],
            label=row["label"],
            symptoms=tuple(filter(None, row["symptoms"].split("|"))),
            farmer_code=row["farmer_code"],
            farm_code=row["farm_code"],
            device=row["device"],
        ))
    if len({case.case_id for case in cases}) != len(cases):
        raise DatasetError("Case identifiers are not unique.")
    return cases


def load_splits(folder: Path) -> dict[str, tuple[str, str]]:
    """Return the split and group of every case from splits.csv."""
    path = folder / "splits.csv"
    if not path.is_file():
        raise DatasetError("splits.csv is missing. Run evaluation.split first.")
    with path.open(encoding="utf-8", newline="") as source:
        return {
            row["case_id"]: (row["split"], row["group"]) for row in csv.DictReader(source)
        }


def cases_in_split(folder: Path, split: str) -> tuple[list[Case], list[str]]:
    """Return the cases of one split and the group of each case."""
    splits = load_splits(folder)
    cases = load_cases(folder)
    unknown = [case.case_id for case in cases if case.case_id not in splits]
    if unknown:
        raise DatasetError(f"{len(unknown)} cases have no split. Run evaluation.split.")
    chosen = [case for case in cases if splits[case.case_id][0] == split]
    return chosen, [splits[case.case_id][1] for case in chosen]
