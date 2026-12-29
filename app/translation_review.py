"""Show new Somali wording only as far as the owner's decisions allow.

The owner writes one status for each line of translations/somali-owner-approval.csv:

* approved          The Somali text is used. A text in "correction" is used instead
                    of the draft when that column is filled in.
* pending           Not decided. The page keeps what "before_approval" says.
* needs-correction  The Somali text is not good enough. The page shows English.

Safety, permission and consent lines are missing from the main Somali catalog on
purpose, so they stay in English, or hidden, until they are approved. Decisions go
to a separate catalog, so the step can be undone by deleting one folder.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.mofile import write_mo
from babel.messages.pofile import write_po


REVIEW_FILE = Path("translations") / "somali-owner-approval.csv"
REVIEWED_CATALOG = "translations_reviewed"
STATUSES = ("approved", "pending", "needs-correction")
COLUMNS = {"english", "somali_draft", "group", "before_approval", "status", "correction"}
PLACEHOLDER = re.compile(r"%\(\w+\)s|%%")


class TranslationReviewError(ValueError):
    """Raised when a reviewed line could break a page."""


def _read_review(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    # Excel writes semicolons on computers that use a decimal comma.
    header = text.split("\n", 1)[0]
    delimiter = ";" if header.count(";") > header.count(",") else ","
    rows = list(csv.DictReader(text.splitlines(keepends=True), delimiter=delimiter))
    if not rows or not COLUMNS <= set(rows[0]):
        raise TranslationReviewError("The approval file has lost its header row.")
    return rows


def _approved_text(row: dict[str, str], number: int) -> str:
    """Return the approved Somali text after checking that it cannot break a page."""
    somali = (row["correction"] or "").strip() or (row["somali_draft"] or "").strip()
    if not somali:
        raise TranslationReviewError(f"Line {number}: the Somali text is empty.")
    if sorted(PLACEHOLDER.findall(somali)) != sorted(PLACEHOLDER.findall(row["english"])):
        raise TranslationReviewError(
            f"Line {number}: keep every part such as %(disease)s unchanged."
        )
    return somali


def build_reviewed_catalog(review_file: Path, target: Path) -> dict[str, int]:
    """Write the owner's decisions to a separate catalog and count each status."""
    catalog = Catalog(locale="so", project="CropGuard", fuzzy=False)
    counts = dict.fromkeys(STATUSES, 0)
    for number, row in enumerate(_read_review(review_file), start=2):
        status = (row["status"] or "").strip().lower()
        if status not in STATUSES:
            raise TranslationReviewError(
                f'Line {number}: the status must be one of {", ".join(STATUSES)}, '
                f'not "{status}".'
            )
        counts[status] += 1
        if status == "pending":
            continue
        # A rejected line overrides the main catalog with the original English.
        # The consent question has no fallback: it stays hidden as untranslated.
        text = _approved_text(row, number) if status == "approved" else row["english"]
        flags = ("python-format",) if PLACEHOLDER.search(row["english"]) else ()
        catalog.add(row["english"], text, flags=flags)
    folder = target / "so" / "LC_MESSAGES"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "messages.po").open("wb") as output:
        write_po(output, catalog, omit_header=False)
    with (folder / "messages.mo").open("wb") as output:
        write_mo(output, catalog)
    return counts
