"""Text cleanup applied identically to documents and queries."""

import re
import unicodedata

from app.utils.text import normalize_persian

# Tatweel, Arabic vowel marks, bidirectional controls, BOM, soft hyphen and NUL.
# ZWNJ (U+200C) is kept: it is part of Persian spelling.
_NOISE = re.compile("[\u0640\u064b-\u065f\u0670\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff\u00ad\x00]")
_SPACES = re.compile(r"[^\S\n]+")
_BLANK_LINES = re.compile(r"\n\s*\n+")


def normalize_text(value: str) -> str:
    # NFKC turns Arabic presentation forms (common in PDF text) back into ordinary letters.
    value = unicodedata.normalize("NFKC", value).replace("\r\n", "\n").replace("\r", "\n")
    value = _SPACES.sub(" ", _NOISE.sub("", value))
    return normalize_persian(_BLANK_LINES.sub("\n\n", value))
