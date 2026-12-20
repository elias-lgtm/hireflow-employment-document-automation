from docx import Document
from PIL import Image
import pytest

from passport_cv.documents import DocumentValidationError, create_applicant_docx, safe_filename


def fields():
    return {
        "Full Name": "Jane Doe",
        "Passport Number": "AB1234567",
        "Nationality": "ETH",
        "Date of Birth": "01 Jan 1990",
        "Date of Expiry": "01 Jan 2030",
    }


def template_file(path):
    doc = Document()
    table = doc.add_table(rows=5, cols=2)
    for i, label in enumerate(("Full Name", "Passport Number", "Nationality", "Date of Birth", "Date of Expiry")):
        table.cell(i, 0).text = label
        table.cell(i, 1).text = "Template value"
    doc.add_paragraph("Photo: {{PASSPORT_PHOTO}}")
    doc.save(path)


def test_safe_filename_removes_unsafe_characters():
    assert safe_filename("../../Jane Doe") == "Jane_Doe_CV.docx"
    assert safe_filename("...") == "applicant_CV.docx"


def test_creates_reviewable_cv_and_inserts_photo(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    output = tmp_path / "generated"
    template_file(template)
    Image.new("RGB", (80, 100), "white").save(photo)

    result = create_applicant_docx(template, photo, output, fields())

    assert result == output / "Jane_Doe_CV.docx"
    generated = Document(result)
    assert generated.tables[0].cell(0, 1).text == "Jane Doe"
    assert generated.tables[0].cell(1, 1).text == "AB1234567"
    assert generated.tables[0].cell(2, 1).text == "ETH"
    assert len(generated.inline_shapes) == 1
    assert any("REVIEW REQUIRED" in p.text for p in generated.paragraphs)


def test_rejects_missing_required_value(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    template_file(template)
    Image.new("RGB", (40, 40), "white").save(photo)
    applicant = fields()
    applicant["Passport Number"] = ""

    with pytest.raises(DocumentValidationError, match="Passport Number"):
        create_applicant_docx(template, photo, tmp_path / "out", applicant)


def test_rejects_template_missing_required_label(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    doc = Document()
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Full Name"
    doc.save(template)
    Image.new("RGB", (40, 40), "white").save(photo)

    with pytest.raises(DocumentValidationError, match="missing required field labels"):
        create_applicant_docx(template, photo, tmp_path / "out", fields())


def test_does_not_overwrite_existing_cv_without_permission(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    output = tmp_path / "out"
    template_file(template)
    Image.new("RGB", (40, 40), "white").save(photo)
    result = create_applicant_docx(template, photo, output, fields())
    original = result.read_bytes()

    with pytest.raises(FileExistsError, match="--overwrite"):
        create_applicant_docx(template, photo, output, fields())
    assert result.read_bytes() == original


def test_explicit_overwrite_replaces_existing_cv(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    output = tmp_path / "out"
    template_file(template)
    Image.new("RGB", (40, 40), "white").save(photo)
    first = create_applicant_docx(template, photo, output, fields())
    second = create_applicant_docx(template, photo, output, fields(), overwrite=True)
    assert second == first


def test_missing_photo_placeholder_adds_template_note(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    doc = Document()
    table = doc.add_table(rows=5, cols=2)
    for i, label in enumerate(("Full Name", "Passport Number", "Nationality", "Date of Birth", "Date of Expiry")):
        table.cell(i, 0).text = label
    doc.save(template)
    Image.new("RGB", (40, 40), "white").save(photo)

    result = create_applicant_docx(template, photo, tmp_path / "out", fields())
    generated = Document(result)
    assert any("{{PASSPORT_PHOTO}}" in p.text for p in generated.paragraphs)
