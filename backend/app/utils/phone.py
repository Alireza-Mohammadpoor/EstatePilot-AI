"""Iranian phone number normalization (accepts Persian/Arabic digits)."""

import re

from app.utils.text import to_ascii_digits


def normalize_phone(raw: str) -> str:
    """Return E.164. Iranian local forms (09.., 9.., 0098.., +98..) become +98XXXXXXXXXX."""
    value = re.sub(r"[\s\-().\u200c\u200e\u200f]", "", to_ascii_digits(raw))
    if value.startswith("00"):
        value = "+" + value[2:]
    if value.startswith("+"):
        digits = value[1:]
    elif value.startswith("0"):
        digits = "98" + value[1:]
    elif value.startswith("98") and len(value) == 12:
        digits = value
    elif value.startswith("9") and len(value) == 10:
        digits = "98" + value
    else:
        digits = value
    if not digits.isdigit() or not 8 <= len(digits) <= 15:
        raise ValueError("Invalid phone number")
    if digits.startswith("98") and len(digits) != 12:
        raise ValueError("Invalid Iranian phone number")
    return "+" + digits
