"""Conservative ICAO TD3 passport MRZ parsing and check-digit validation."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date


class MRZError(ValueError):
    """Raised when passport MRZ text is incomplete or fails validation."""


@dataclass(frozen=True)
class PassportData:
    surname: str
    given_names: str
    passport_number: str
    nationality: str
    date_of_birth: date
    sex: str
    expiry_date: date


_WEIGHTS = (7, 3, 1)
_VALUES = {str(i): i for i in range(10)} | {chr(65+i): 10+i for i in range(26)} | {"<": 0}


def check_digit(value: str) -> str:
    try:
        total = sum(_VALUES[ch] * _WEIGHTS[i % 3] for i, ch in enumerate(value))
    except KeyError as exc:
        raise MRZError(f"Invalid MRZ character: {exc.args[0]}") from exc
    return str(total % 10)


def _date(raw: str, birth: bool) -> date:
    if not re.fullmatch(r"\d{6}", raw):
        raise MRZError(f"Invalid MRZ date field: {raw!r}")
    yy, mm, dd = int(raw[:2]), int(raw[2:4]), int(raw[4:])
    today = date.today()
    candidates = []
    for century in (1900, 2000, 2100):
        try:
            candidate = date(century + yy, mm, dd)
        except ValueError:
            continue
        if birth:
            plausible = candidate <= today and (today - candidate).days <= 125 * 366
        else:
            # Expiry dates far outside a realistic passport validity window are
            # rejected rather than silently reinterpreted in another century.
            earliest = date(today.year - 15, today.month, min(today.day, 28))
            latest = date(today.year + 20, today.month, min(today.day, 28))
            plausible = earliest <= candidate <= latest
        if plausible:
            candidates.append(candidate)
    if not candidates:
        raise MRZError(f"Could not resolve MRZ date {raw!r}; manual review required")
    return max(candidates) if birth else min(candidates)


def parse_td3(text: str) -> PassportData:
    lines = [re.sub(r"\s+", "", line).upper() for line in text.splitlines() if line.strip()]
    if len(lines) != 2 or any(len(line) != 44 for line in lines):
        raise MRZError("Expected exactly two TD3 MRZ lines, each 44 characters.")
    l1, l2 = lines
    if any(ch not in _VALUES for ch in l1 + l2) or not l1.startswith("P<"):
        raise MRZError("MRZ contains unsupported characters or is not a TD3 passport.")
    if not l2[0:9].isalnum() or not l2[10:13].isalpha():
        raise MRZError("Passport number or nationality field is malformed.")
    for field, digit, label in ((l2[:9], l2[9], "passport number"),
                                (l2[13:19], l2[19], "date of birth"),
                                (l2[21:27], l2[27], "expiry date")):
        if not digit.isdigit() or check_digit(field) != digit:
            raise MRZError(f"{label.title()} check digit failed; verify passport image.")
    composite = l2[:10] + l2[13:20] + l2[21:43]
    if check_digit(composite) != l2[43]:
        raise MRZError("Composite MRZ check digit failed; verify the full MRZ.")
    names = l1[5:44].split("<<", 1)
    surname = names[0].replace("<", " ").strip()
    given = names[1].replace("<", " ").strip() if len(names) > 1 else ""
    if not surname:
        raise MRZError("Surname is missing from MRZ.")
    sex_code = l2[20]
    if sex_code not in "MFX<":
        raise MRZError("Unrecognized sex marker in MRZ.")
    return PassportData(surname.title(), given.title(), l2[:9].replace("<", ""),
                        l2[10:13], _date(l2[13:19], True),
                        "Unspecified" if sex_code in "X<" else ("Male" if sex_code == "M" else "Female"),
                        _date(l2[21:27], False))
