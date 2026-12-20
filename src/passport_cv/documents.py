"""Safe Word-template population. Applicant documents remain local."""
import os
import re
import tempfile
from pathlib import Path

from docx import Document
from docx.shared import Inches


class DocumentValidationError(ValueError):
    """Raised when applicant data or the CV template is incomplete."""


_REQUIRED_FIELDS = ("Passport Number", "Nationality", "Date of Birth", "Date of Expiry")


def _replace_cell_text(cell, value: str) -> None:
    paragraph = cell.paragraphs[0] if cell.paragraphs else cell.add_paragraph()
    if paragraph.runs:
        paragraph.runs[0].text = value
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(value)
    for extra in cell.paragraphs[1:]:
        for run in extra.runs:
            run.text = ""


def safe_filename(name: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return (value[:80] or "applicant") + "_CV.docx"


def _validate_fields(fields: dict[str, str]) -> None:
    name = fields.get("Full Name") or fields.get("Name")
    required = {"Full Name": name, **{key: fields.get(key) for key in _REQUIRED_FIELDS}}
    missing = [key for key, value in required.items() if not value or not value.strip()]
    if missing:
        raise DocumentValidationError(
            "Required applicant information is missing: " + ", ".join(missing)
        )


def create_applicant_docx(
    template: Path,
    passport_image: Path,
    output_dir: Path,
    fields: dict[str, str],
    *,
    overwrite: bool = False,
) -> Path:
    if not template.is_file():
        raise FileNotFoundError(f"Word template not found: {template}")
    if not passport_image.is_file():
        raise FileNotFoundError(f"Passport image not found: {passport_image}")
    _validate_fields(fields)

    doc = Document(template)
    available_labels = set()
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells[:-1]:
                label = cell.text.strip().rstrip(":").casefold()
                if label:
                    available_labels.add(label)

    name_labels = {"full name", "name"}
    if not available_labels.intersection(name_labels):
        raise DocumentValidationError(
            "The CV template is missing a name field label (Full Name or Name)."
        )
    missing_labels = [
        label for label in _REQUIRED_FIELDS if label.casefold() not in available_labels
    ]
    if missing_labels:
        raise DocumentValidationError(
            "The CV template is missing required field labels: "
            + ", ".join(missing_labels)
        )

    for table in doc.tables:
        for row in table.rows:
            for i, cell in enumerate(row.cells[:-1]):
                label = cell.text.strip().rstrip(":").casefold()
                for key, value in fields.items():
                    if label == key.casefold():
                        _replace_cell_text(row.cells[i + 1], value)

    inserted = False
    for paragraph in doc.paragraphs:
        if "{{PASSPORT_PHOTO}}" in paragraph.text:
            for run in paragraph.runs:
                run.text = run.text.replace("{{PASSPORT_PHOTO}}", "")
            paragraph.add_run().add_picture(str(passport_image), width=Inches(1.35))
            inserted = True
            break
    if not inserted:
        doc.add_paragraph("Template note: add {{PASSPORT_PHOTO}} where the photo belongs.")
    doc.add_paragraph("REVIEW REQUIRED: Verify every extracted field against the original passport.")

    output_dir.mkdir(parents=True, exist_ok=True)
    name = fields.get("Full Name") or fields.get("Name") or "applicant"
    destination = output_dir / safe_filename(name)
    if destination.exists() and not overwrite:
        raise FileExistsError(
            f"CV already exists: {destination}. Use --overwrite only after checking the existing file."
        )

    fd, temporary = tempfile.mkstemp(suffix=".docx", dir=output_dir)
    os.close(fd)
    try:
        doc.save(temporary)
        if overwrite:
            os.replace(temporary, destination)
        else:
            # A hard link creates the destination only if it does not already exist.
            # This avoids a check-then-replace race that could overwrite another file.
            os.link(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return destination
