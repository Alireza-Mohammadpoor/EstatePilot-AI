_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ARABIC_LETTERS = str.maketrans({"ي": "ی", "ك": "ک"})


def to_ascii_digits(value: str) -> str:
    return value.translate(_DIGITS)


def normalize_persian(value: str) -> str:
    """Unify Arabic vs Persian letter forms so search and embeddings are consistent."""
    return value.translate(_ARABIC_LETTERS).strip()
