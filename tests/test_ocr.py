from datetime import date

import cv2
import numpy as np
import pytest

from passport_cv.mrz import check_digit, parse_td3
from passport_cv.ocr import extract_mrz


def valid_mrz():
    first = "P<ETHDOE<<JANE<MARIA<<<<<<<<<<<<<<<<<<<<<<"
    first = first.ljust(44, "<")[:44]
    number, dob, expiry = "AB1234567", "900101", "300101"
    second = (
        number + check_digit(number) + "ETH" + dob + check_digit(dob) + "F"
        + expiry + check_digit(expiry) + "ABCDEFGHIJKLMNO"
    )
    composite = second[:10] + second[13:20] + second[21:43]
    second += check_digit(composite)
    return first + "\n" + second


def test_ocr_retries_until_check_digit_valid_candidate(monkeypatch, tmp_path):
    image_path = tmp_path / "passport.png"
    assert cv2.imwrite(str(image_path), np.full((600, 900, 3), 255, dtype=np.uint8))
    mrz = valid_mrz()
    responses = iter(["unreadable text", mrz])

    monkeypatch.setattr(
        "passport_cv.ocr.pytesseract.image_to_string",
        lambda *_args, **_kwargs: next(responses),
    )

    result = extract_mrz(image_path)

    assert result == mrz
    assert parse_td3(result).date_of_birth == date(1990, 1, 1)


def test_ocr_rejects_text_without_valid_mrz(monkeypatch, tmp_path):
    image_path = tmp_path / "passport.png"
    assert cv2.imwrite(str(image_path), np.full((600, 900, 3), 255, dtype=np.uint8))
    monkeypatch.setattr(
        "passport_cv.ocr.pytesseract.image_to_string",
        lambda *_args, **_kwargs: "A" * 44 + "\n" + "B" * 44,
    )

    with pytest.raises(ValueError, match="Could not read a valid"):
        extract_mrz(image_path)


def test_ocr_rejects_too_small_image(tmp_path):
    image_path = tmp_path / "tiny.png"
    assert cv2.imwrite(str(image_path), np.full((50, 50, 3), 255, dtype=np.uint8))

    with pytest.raises(ValueError, match="too small"):
        extract_mrz(image_path)
