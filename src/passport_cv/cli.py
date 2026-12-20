"""HireFlow command-line interface."""
from pathlib import Path

import argparse

from .documents import create_applicant_docx
from .mrz import MRZError, parse_td3
from .ocr import extract_mrz


_REVIEW_FIELDS = (
    "Full Name",
    "Passport Number",
    "Nationality",
    "Date of Birth",
    "Sex",
    "Date of Expiry",
)


def review_applicant_fields(
    fields: dict[str, str], input_fn=input
) -> dict[str, str] | None:
    """Let staff correct OCR output and explicitly approve it before CV creation."""
    reviewed = fields.copy()
    print("\nPASSPORT DATA REVIEW")
    print("Compare each value with the original passport. Press Enter to keep it.")
    for label in _REVIEW_FIELDS:
        current = reviewed[label]
        correction = input_fn(f"{label} [{current}]: ").strip()
        if correction:
            reviewed[label] = correction

    reviewed["Name"] = reviewed["Full Name"]
    confirmation = input_fn(
        "\nAfter checking the passport, type GENERATE to create the draft CV: "
    ).strip()
    if confirmation != "GENERATE":
        return None
    return reviewed


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="hireflow",
        description=(
            "HireFlow — Employment Document Automation. "
            "Prepare a draft applicant CV from a passport MRZ."
        ),
    )
    parser.add_argument("--passport", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument("--tesseract", help="Optional path to Tesseract executable.")
    parser.add_argument("--date-of-issue", help="Manual entry; never inferred.")
    parser.add_argument("--place-of-birth", help="Manual entry; never guessed.")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing CV with the same applicant filename.",
    )
    args = parser.parse_args()
    try:
        data = parse_td3(extract_mrz(args.passport, args.tesseract))
        full_name = " ".join(x for x in (data.given_names, data.surname) if x)
        fields = {
            "Full Name": full_name,
            "Name": full_name,
            "Passport Number": data.passport_number,
            "Nationality": data.nationality,
            "Date of Birth": data.date_of_birth.strftime("%d %b %Y"),
            "Sex": data.sex,
            "Date of Expiry": data.expiry_date.strftime("%d %b %Y"),
            "Date of Issue": args.date_of_issue or "MANUAL ENTRY REQUIRED",
            "Place of Birth": args.place_of_birth or "MANUAL ENTRY REQUIRED",
        }
        reviewed_fields = review_applicant_fields(fields)
        if reviewed_fields is None:
            print("CV generation cancelled. No document was created.")
            return 1

        output = create_applicant_docx(
            args.template,
            args.passport,
            args.output_dir,
            reviewed_fields,
            overwrite=args.overwrite,
        )
        print(f"Draft CV created: {output}")
        print("Review the completed CV against the original passport before use.")
        return 0
    except (MRZError, FileNotFoundError, ValueError, OSError, EOFError) as exc:
        parser.exit(2, f"HireFlow: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
