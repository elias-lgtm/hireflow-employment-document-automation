"""OCR preprocessing for passport MRZ regions."""
from pathlib import Path

import cv2
import pytesseract


def extract_mrz(image_path: Path, tesseract_cmd: str | None = None) -> str:
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    image = cv2.imread(str(image_path))
    if image is None:
        raise FileNotFoundError(f"Cannot open passport image: {image_path}")
    height = image.shape[0]
    roi = image[int(height * 0.62):height, :]
    if roi.size == 0:
        raise ValueError("Passport image is too small for MRZ extraction.")
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.bilateralFilter(gray, 9, 75, 75)
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    config = "--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"
    raw = pytesseract.image_to_string(binary, config=config)
    lines = ["".join(c for c in line.upper() if c.isalnum() or c == "<") for line in raw.splitlines()]
    candidates = [line for line in lines if len(line) >= 40]
    if len(candidates) < 2:
        raise ValueError("Could not read both MRZ lines. Retake a clear, flat, well-lit image.")
    return "\n".join(candidates[:2])
