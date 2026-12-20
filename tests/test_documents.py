from docx import Document
from PIL import Image

from passport_cv.documents import create_applicant_docx, safe_filename


def test_safe_filename_removes_unsafe_characters():
    assert safe_filename("../../Jane Doe") == "Jane_Doe_CV.docx"
    assert safe_filename("...") == "applicant_CV.docx"


def test_creates_reviewable_cv_and_inserts_photo(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    output_dir = tmp_path / "generated"

    document = Document()
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Full Name"
    table.cell(0, 1).text = "Applicant name"
    table.cell(1, 0).text = "Passport Number"
    table.cell(1, 1).text = "Passport number"
    document.add_paragraph("Photo: {{PASSPORT_PHOTO}}")
    document.save(template)
    Image.new("RGB", (80, 100), "white").save(photo)

    result = create_applicant_docx(
        template,
        photo,
        output_dir,
        {"Full Name": "Jane Doe", "Passport Number": "AB1234567"},
    )

    assert result == output_dir / "Jane_Doe_CV.docx"
    generated = Document(result)
    assert generated.tables[0].cell(0, 1).text == "Jane Doe"
    assert generated.tables[0].cell(1, 1).text == "AB1234567"
    assert len(generated.inline_shapes) == 1
    assert any("REVIEW REQUIRED" in paragraph.text for paragraph in generated.paragraphs)


def test_missing_photo_placeholder_adds_template_note(tmp_path):
    template = tmp_path / "template.docx"
    photo = tmp_path / "passport.png"
    Document().save(template)
    Image.new("RGB", (40, 40), "white").save(photo)

    result = create_applicant_docx(template, photo, tmp_path / "out", {"Full Name": "Test"})
    generated = Document(result)

    assert any("{{PASSPORT_PHOTO}}" in p.text for p in generated.paragraphs)
