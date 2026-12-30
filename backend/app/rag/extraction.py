"""Plain text from uploaded knowledge files. Uploads are untrusted input."""

import io
import zipfile
from pathlib import PurePath
from xml.etree import ElementTree

from pypdf import PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 200_000
_MAX_DOCX_XML_BYTES = 20 * 1024 * 1024
_MAX_PDF_PAGES = 200
_WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ExtractionError(ValueError):
    """The file cannot be turned into text. The message is safe to show to the uploader."""


def _plain(data: bytes) -> str:
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        return data.decode(encoding)
    except UnicodeDecodeError as exc:
        raise ExtractionError("Text files must be UTF-8 or UTF-16") from exc


def _docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > _MAX_DOCX_XML_BYTES:
                raise ExtractionError("Document is too large")
            xml = archive.read(info)
        if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:  # entity expansion attacks
            raise ExtractionError("Document contains a forbidden XML declaration")
        root = ElementTree.fromstring(xml)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, RuntimeError, NotImplementedError) as exc:
        raise ExtractionError("Not a readable .docx file") from exc
    parts = {f"{_WORD}tab": "\t", f"{_WORD}br": "\n"}
    paragraphs = (
        "".join(node.text or "" if node.tag == f"{_WORD}t" else parts.get(node.tag, "") for node in paragraph.iter())
        for paragraph in root.iter(f"{_WORD}p")
    )
    return "\n\n".join(paragraphs)


def _pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ExtractionError("Encrypted PDF files are not supported")
        if len(reader.pages) > _MAX_PDF_PAGES:
            raise ExtractionError(f"PDF has more than {_MAX_PDF_PAGES} pages")
        pages: list[str] = []
        total = 0
        for page in reader.pages:
            pages.append(page.extract_text() or "")
            total += len(pages[-1])
            if total > MAX_TEXT_CHARS:
                break  # the length check below rejects it
        return "\n\n".join(pages)
    except ExtractionError:
        raise
    except Exception as exc:  # pypdf raises many types on malformed input
        raise ExtractionError("Not a readable PDF file") from exc


_EXTRACTORS = {".txt": _plain, ".md": _plain, ".docx": _docx, ".pdf": _pdf}


def extract_text(filename: str, data: bytes) -> str:
    extractor = _EXTRACTORS.get(PurePath(filename).suffix.lower())
    if extractor is None:
        raise ExtractionError("Supported file types: " + ", ".join(_EXTRACTORS))
    if len(data) > MAX_FILE_BYTES:
        raise ExtractionError("File is larger than 5 MB")
    text = extractor(data).replace("\x00", "").strip()
    if len(text) < 10:
        raise ExtractionError("No readable text found (scanned pages need OCR, which is not supported)")
    if len(text) > MAX_TEXT_CHARS:
        raise ExtractionError(f"Extracted text is longer than {MAX_TEXT_CHARS} characters; split the file")
    return text
