"""Sentence/paragraph-aware chunking with Persian punctuation support."""

import re

from app.rag.normalization import normalize_text

_SENTENCE_END = re.compile(r"(?<=[.!?؟؛])\s+|\n{2,}")


def chunk_text(text: str, max_chars: int = 900, overlap: int = 120) -> list[str]:
    if max_chars <= 0 or not 0 <= overlap < max_chars // 2:
        raise ValueError("Require max_chars > 0 and 0 <= overlap < max_chars / 2")
    pieces: list[str] = []
    for sentence in _SENTENCE_END.split(normalize_text(text)):
        sentence = sentence.strip()
        while len(sentence) > max_chars:  # hard-split very long sentences at a space
            cut = sentence.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if sentence:
            pieces.append(sentence)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) + 1 > max_chars:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            tail = tail[tail.find(" ") + 1:] if " " in tail else ""
            current = tail if len(tail) + len(piece) + 1 <= max_chars else ""
        current = f"{current} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks
