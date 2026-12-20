from datetime import date

import cv2
import numpy as np
import pytest

from passport_cv.mrz import check_digit, parse_td3
from passport_cv.ocr import extract_mrz


def valid_mrz():
    first = "P<ETHDOE<<JANE<MARIA".ljust(44, "<")
    number, dob, expiry = "AB1234567", "900101", "300101"
    personal_number = "ABCDEFGHIJKLMN"
    second = (
        number + check_digit(number) + "ETH" + dob + check_digit(dob) + "F"
        + expiry + check_digit(expiry)
        + personal_number + check_digit(personal_number)
    )
    composite = second[:10] + second[13:20] + second[21:43]
    second += check_digit(composite)
    assert len(first) == 44 and len(second) == 44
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


def test_tesseract_reads_synthetic_mrz_characters(tmp_path):
    import shutil
    from pathlib import Path

    from PIL import Image, ImageDraw, ImageFont
    import pytesseract

    if shutil.which("tesseract") is None:
        pytest.skip("Tesseract is not installed")
    font_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
    if not font_path.is_file():
        pytest.skip("DejaVu Sans Mono test font is not installed")

    image = Image.new("RGB", (1000, 220), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), 72)
    draw.text((40, 65), "AB1234567", fill="black", font=font)
    image_path = tmp_path / "synthetic-mrz-characters.png"
    image.save(image_path)

    recognized = pytesseract.image_to_string(
        image_path,
        config="--oem 3 --psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    )
    assert "AB1234567" in "".join(character for character in recognized if character.isalnum())
