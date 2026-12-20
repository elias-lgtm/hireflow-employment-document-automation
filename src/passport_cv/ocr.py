"""Robust OCR extraction for ICAO TD3 passport MRZ regions."""
from pathlib import Path

import cv2
import pytesseract

from .mrz import MRZError, parse_td3


_TESSERACT_CONFIG = (
    "--oem 3 --psm {psm} "
    "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"
)


def _candidate_lines(raw: str) -> list[str]:
    return [
        "".join(char for char in line.upper() if char.isalnum() or char == "<")
        for line in raw.splitlines()
    ]


def extract_mrz(image_path: Path, tesseract_cmd: str | None = None) -> str:
    """Read and validate a TD3 MRZ, trying several lower-page crops and thresholds."""
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    image = cv2.imread(str(image_path))
    if image is None:
        raise FileNotFoundError(f"Cannot open passport image: {image_path}")

    height, width = image.shape[:2]
    if height < 100 or width < 100:
        raise ValueError("Passport image is too small for reliable MRZ extraction.")

    seen: set[str] = set()
    for top_fraction in (0.55, 0.62, 0.68):
        roi = image[int(height * top_fraction):height, :]
        if roi.size == 0:
            continue

        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        gray = cv2.bilateralFilter(gray, 9, 75, 75)
        thresholded = (
            cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
            cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
            ),
        )

        for processed in thresholded:
            for psm in (6, 11):
                raw = pytesseract.image_to_string(
                    processed, config=_TESSERACT_CONFIG.format(psm=psm)
                )
                lines = [line for line in _candidate_lines(raw) if len(line) == 44]
                for first_index, first in enumerate(lines):
                    for second in lines[first_index + 1:]:
                        candidate = f"{first}\n{second}"
                        if candidate in seen:
                            continue
                        seen.add(candidate)
                        try:
                            parse_td3(candidate)
                        except MRZError:
                            continue
                        return candidate

    raise ValueError(
        "Could not read a valid two-line passport MRZ. "
        "Check image focus, lighting, framing, and passport orientation, then retry. "
        "If it still fails, enter the details manually and verify them against the passport."
    )
