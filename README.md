# HireFlow — Employment Document Automation

[![HireFlow checks](https://github.com/elias-lgtm/hireflow-employment-document-automation/actions/workflows/tests.yml/badge.svg)](https://github.com/elias-lgtm/hireflow-employment-document-automation/actions/workflows/tests.yml)

A local-first Python application grown from an employment-agency workflow: read passport MRZ details and prepare a draft applicant CV from a Word template.

## Capabilities
- OpenCV preprocessing and Tesseract OCR for the passport's two-line ICAO TD3 MRZ.
- Field-level and composite MRZ check-digit validation.
- Conservative two-digit date interpretation; invalid or implausible data is rejected for manual review.
- Word table population that preserves the first run's formatting in each target cell.
- Passport photo placement at an explicit `{{PASSPORT_PHOTO}}` template placeholder.
- Manual entry for date of issue and place of birth; neither is guessed.
- Interactive pre-generation review: staff can correct extracted fields and must explicitly type `GENERATE` before a CV is created.
- Required applicant-data and template-label checks before a CV can be generated.
- Safe output filenames, temporary-file saving, and a mandatory review reminder.
- Existing CVs are protected from accidental replacement; use `--overwrite` only when replacement is intentional.

## Requirements
Python 3.10+, Microsoft Word-compatible `.docx` template, and Tesseract OCR installed separately: https://github.com/tesseract-ocr/tesseract

## Install
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Run
```powershell
hireflow --passport .\passport.jpg --template .\template.docx --output-dir .\output --tesseract "C:\Program Files\Tesseract-OCR\tesseract.exe"
```
After OCR, HireFlow displays the extracted name, passport number, nationality, date of birth, sex, and expiry date for staff verification. Staff can correct values before continuing and must type `GENERATE` to approve CV creation; any other response cancels without creating a document. The template must contain table rows for `Full Name` (or `Name`), `Passport Number`, `Nationality`, `Date of Birth`, and `Date of Expiry`. HireFlow stops rather than creating a CV if required applicant data or one of these template labels is missing. Add optional rows such as `Sex`, `Date of Issue`, and `Place of Birth` when needed. Add `{{PASSPORT_PHOTO}}` in a paragraph where the photo should be inserted. Date of issue and place of birth must be provided manually if required by the template. If a CV with the same applicant filename already exists, generation stops; add `--overwrite` only after checking that replacing it is appropriate.

## Tests
```powershell
pytest
ruff check .
```

## Privacy
Passport images and CVs contain sensitive personal data. Use only with authorization, store files on a trusted local device, limit access, and follow the agency's retention policy. Never commit real applicant files. OCR can misread characters; every generated CV is a draft requiring human verification. CI checks the OCR workflow and Tesseract with synthetic test data, but this does not establish recognition accuracy on real passport scans. Validate image quality and extraction behavior with authorized, appropriately protected test material before operational use.

## Scope and limitations
This version supports TD3 passport MRZ only. OCR depends on image quality and layout. Template labels must match the supported fields. It does not include a database, cloud service, GUI, or batch processing.

## Project origin
The initial idea came from a real passport-to-CV preparation workflow in an employment-agency setting. The package structure, validation, CLI, document safeguards, tests, and documentation are engineering improvements built on that original workflow.
