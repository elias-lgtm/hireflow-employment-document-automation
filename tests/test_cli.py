from passport_cv.cli import review_applicant_fields


def test_review_allows_corrections_and_requires_explicit_generation():
    fields = {
        "Full Name": "JANE DOE",
        "Name": "JANE DOE",
        "Passport Number": "AB1234567",
        "Nationality": "ETH",
        "Date of Birth": "01 Jan 1990",
        "Sex": "F",
        "Date of Expiry": "01 Jan 2030",
    }
    answers = iter(["Jane Maria Doe", "", "", "", "", "", "GENERATE"])

    reviewed = review_applicant_fields(fields, input_fn=lambda _prompt: next(answers))

    assert reviewed is not None
    assert reviewed["Full Name"] == "Jane Maria Doe"
    assert reviewed["Name"] == "Jane Maria Doe"
    assert fields["Full Name"] == "JANE DOE"


def test_review_cancels_when_generation_is_not_explicitly_approved():
    fields = {
        "Full Name": "JANE DOE",
        "Name": "JANE DOE",
        "Passport Number": "AB1234567",
        "Nationality": "ETH",
        "Date of Birth": "01 Jan 1990",
        "Sex": "F",
        "Date of Expiry": "01 Jan 2030",
    }
    answers = iter(["", "", "", "", "", "", "NO"])

    reviewed = review_applicant_fields(fields, input_fn=lambda _prompt: next(answers))

    assert reviewed is None
