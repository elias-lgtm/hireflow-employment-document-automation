from datetime import date

import pytest

from passport_cv.mrz import MRZError, check_digit, parse_td3


def fixture(expiry="300101"):
    first = "P<ETHDOE<<JANE<MARIA<<<<<<<<<<<<<<<<<<<<<<"
    first = first.ljust(44, "<")[:44]
    number, dob, optional = "AB1234567", "900101", "ABCDEFGHIJKLMNO"
    second = (
        number + check_digit(number) + "ETH" + dob + check_digit(dob) + "F"
        + expiry + check_digit(expiry) + optional
    )
    composite = second[:10] + second[13:20] + second[21:43]
    second += check_digit(composite)
    assert len(first) == len(second) == 44
    return first + "\n" + second


def test_known_check_digit():
    assert check_digit("AB1234567") == "1"


def test_valid_td3_parses():
    result = parse_td3(fixture())
    assert result.surname == "Doe"
    assert result.given_names == "Jane Maria"
    assert result.passport_number == "AB1234567"
    assert result.date_of_birth == date(1990, 1, 1)


def test_rejects_bad_check_digit():
    lines = fixture().splitlines()
    lines[1] = lines[1][:9] + ("0" if lines[1][9] != "0" else "1") + lines[1][10:]
    with pytest.raises(MRZError, match="check digit"):
        parse_td3("\n".join(lines))


def test_rejects_bad_length():
    with pytest.raises(MRZError, match="44"):
        parse_td3("P<ETH\n" + "A" * 44)


def test_does_not_shift_old_expiry_into_next_century():
    # 2010 is long expired; it must not be reinterpreted as 2110.
    with pytest.raises(MRZError, match="Could not resolve MRZ date"):
        parse_td3(fixture(expiry="100101"))


def test_rejects_impossible_calendar_date():
    with pytest.raises(MRZError, match="Could not resolve MRZ date"):
        parse_td3(fixture(expiry="301332"))
