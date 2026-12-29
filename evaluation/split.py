"""Split field cases by farm so that related photos never cross splits.

Usage:  python -m evaluation.split DATA_FOLDER [--hold-out-farm CODE]
            [--hold-out-device NAME]

Cases are joined when they share a farmer, a farm, or a near-identical photo.
Existing assignments never change, so the test split stays sealed when new cases
arrive.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from evaluation.dataset import Case, DatasetError, load_cases, load_splits


SHARES = {"train": 0.6, "validation": 0.2, "test": 0.2}
NEAR_DUPLICATE_BITS = 6


def photo_fingerprint(path: Path) -> np.ndarray:
    """Return a 256-bit difference hash that survives resizing and saving again."""
    with Image.open(path) as source:
        gray = ImageOps.exif_transpose(source).convert("L").resize((17, 16))
    pixels = np.asarray(gray, dtype=np.int16)
    return (pixels[:, 1:] > pixels[:, :-1]).ravel()


def group_cases(cases: list[Case]) -> list[int]:
    """Join related cases and return one group number for each case."""
    parent = list(range(len(cases)))

    def root(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    first: dict[tuple[str, str], int] = {}
    prints = np.array([photo_fingerprint(case.photo) for case in cases])
    for index, case in enumerate(cases):
        for key in (
            ("farmer", case.farmer_code), ("farm", case.farm_code), ("file", case.sha256)
        ):
            if key[1]:
                parent[root(index)] = root(first.setdefault(key, index))
        near = np.flatnonzero(
            (prints[:index] != prints[index]).sum(axis=1) <= NEAR_DUPLICATE_BITS
        )
        for other in near:
            parent[root(index)] = root(int(other))
    return [root(index) for index in range(len(cases))]


def assign_splits(  # pylint: disable=too-many-locals
    cases: list[Case],
    known: dict[str, tuple[str, str]],
    held_farms: frozenset[str] = frozenset(),
    held_devices: frozenset[str] = frozenset(),
) -> dict[str, tuple[str, str]]:
    """Keep old assignments, then fill each split towards its share."""
    groups = group_cases(cases)
    members: dict[int, list[Case]] = {}
    for case, group in zip(cases, groups):
        members.setdefault(group, []).append(case)

    result: dict[str, tuple[str, str]] = {}
    counts = dict.fromkeys(SHARES, 0)
    waiting = []
    for items in members.values():
        name = "group-" + min(case.sha256 for case in items)[:12]
        old = {known[case.case_id][0] for case in items if case.case_id in known}
        held = any(
            case.farm_code in held_farms or case.device in held_devices for case in items
        )
        old.discard("excluded")
        if len(old) > 1 or (held and old - {"test"}):
            # New evidence links two splits. Using these cases would leak, so none count.
            chosen = "excluded"
        elif old:
            chosen = old.pop()
        elif held:
            chosen = "test"
        else:
            waiting.append((name, items))
            continue
        for case in items:
            result[case.case_id] = (chosen, name)
        if chosen in counts:
            counts[chosen] += len(items)

    # Large groups first, then a stable pseudo-random order that nobody chooses.
    waiting.sort(
        key=lambda item: (-len(item[1]), hashlib.sha256(item[0].encode()).hexdigest())
    )
    for name, items in waiting:
        total = sum(counts.values()) + len(items)
        missing = {
            split: part * total - counts[split] for split, part in SHARES.items()
        }
        chosen = max(missing, key=missing.get)
        counts[chosen] += len(items)
        for case in items:
            result[case.case_id] = (chosen, name)
    return result


def main() -> None:
    """Create or extend splits.csv."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--hold-out-farm", action="append", default=[])
    parser.add_argument("--hold-out-device", action="append", default=[])
    args = parser.parse_args()
    try:
        known = load_splits(args.folder)
    except DatasetError:
        known = {}
    result = assign_splits(
        load_cases(args.folder), known,
        frozenset(args.hold_out_farm), frozenset(args.hold_out_device),
    )
    with (args.folder / "splits.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("case_id", "split", "group"))
        writer.writerows((case, *value) for case, value in sorted(result.items()))
    for split in (*SHARES, "excluded"):
        print(split, sum(1 for value in result.values() if value[0] == split))


if __name__ == "__main__":
    main()
