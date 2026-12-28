"""Register commands for knowledge updates, field evidence and Somali review."""

from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext

from app.database import get_db
from app.database.knowledge_files import (
    KnowledgeFileError,
    collect_reviewed,
    write_update,
)
from app.database.knowledge_updates import KNOWLEDGE_UPDATES
from app.database.seed import BASELINE
from app.services.field_export import FieldExportError, export_field_cases
from app.translation_review import (
    REVIEW_FILE,
    REVIEWED_CATALOG,
    TranslationReviewError,
    build_reviewed_catalog,
)


@click.command("prepare-knowledge-update")
@click.option("--name", default="Reviewed records", help="Short name for the update.")
@click.option("--write", is_flag=True, help="Write the file. Without it, only report.")
def prepare_knowledge_update(name: str, write: bool) -> None:
    """Check reviewed CSV records and prepare a numbered update file."""
    try:
        records, waiting = collect_reviewed(BASELINE, KNOWLEDGE_UPDATES)
    except KnowledgeFileError as error:
        raise click.ClickException(f"The reviewed records have problems:\n{error}") from error
    for reason in sorted(set(waiting.values())):
        count = sum(1 for value in waiting.values() if value == reason)
        click.echo(f"{count} diseases left out: {reason}.")
    if not records["diseases"]:
        click.echo("No newly reviewed diseases. Nothing to prepare.")
        return
    for row in records["diseases"]:
        click.echo(f"Ready: {row[2]} ({row[1]}).")
    if write:
        version = max([BASELINE.version, *(item.version for item in KNOWLEDGE_UPDATES)]) + 1
        path = write_update(records, version, name)
        click.echo(f"Written: {path.name}. It is applied at the next start.")
    else:
        click.echo("Report only. Add --write to create the update file.")


@click.command("export-field-data")
@click.argument("folder", type=click.Path(file_okay=False, path_type=Path))
@with_appcontext
def export_field_data(folder: Path) -> None:
    """Export permitted, settled cases without names to a new, empty folder."""
    try:
        summary = export_field_cases(
            get_db(), Path(current_app.config["UPLOAD_FOLDER"]), folder
        )
    except FieldExportError as error:
        raise click.ClickException(str(error)) from error
    click.echo(
        f"Exported {summary['exported']} settled cases. "
        f"Left out: {summary['open']} without an agreed label, "
        f"{summary['missing']} with a missing photo file."
    )


@click.command("apply-somali-review")
@click.option("--file", "review_file", type=click.Path(path_type=Path))
@with_appcontext
def apply_somali_review(review_file: Path | None) -> None:
    """Apply the owner's status for each new Somali line."""
    root = Path(current_app.root_path).parent
    try:
        counts = build_reviewed_catalog(
            review_file or root / REVIEW_FILE, root / REVIEWED_CATALOG
        )
    except (OSError, UnicodeError, TranslationReviewError) as error:
        raise click.ClickException(str(error)) from error
    click.echo(
        f"Approved: {counts['approved']} (Somali is used). "
        f"Pending: {counts['pending']} (unchanged). "
        f"Needs correction: {counts['needs-correction']} (English is used). "
        "Restart CropGuard to see the result."
    )


def register_commands(app) -> None:
    """Add the maintenance commands to the Flask command line."""
    app.cli.add_command(prepare_knowledge_update)
    app.cli.add_command(export_field_data)
    app.cli.add_command(apply_somali_review)
