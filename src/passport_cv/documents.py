"""Safe Word-template population. Applicant documents remain local."""
import os
import re
import tempfile
from pathlib import Path

from docx import Document
from docx.shared import Inches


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


def create_applicant_docx(template: Path, passport_image: Path, output_dir: Path,
                           fields: dict[str, str]) -> Path:
    if not template.is_file():
        raise FileNotFoundError(f"Word template not found: {template}")
    if not passport_image.is_file():
        raise FileNotFoundError(f"Passport image not found: {passport_image}")
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = Document(template)
    for table in doc.tables:
        for row in table.rows:
            for i, cell in enumerate(row.cells[:-1]):
                label = cell.text.strip().rstrip(":").casefold()
                for key, value in fields.items():
                    if label == key.casefold():
                        _replace_cell_text(row.cells[i+1], value)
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
    name = fields.get("Full Name") or fields.get("Name") or "applicant"
    destination = output_dir / safe_filename(name)
    fd, temporary = tempfile.mkstemp(suffix=".docx", dir=output_dir)
    os.close(fd)
    try:
        doc.save(temporary)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return destination
