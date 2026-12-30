"""RAG building blocks. No database or network."""

import asyncio
import io
import zipfile

import httpx
import pytest
from agentcore.errors import ProviderError
from agentcore.retry import RetryingLLM

from app.agents.common.tools import TOOLS
from app.core.config import get_settings
from app.integrations.embeddings.base import OpenAICompatibleEmbeddings
from app.integrations.llm.factory import get_llm_provider
from app.rag.chunking import chunk_text
from app.rag.extraction import MAX_FILE_BYTES, ExtractionError, extract_text
from app.rag.normalization import normalize_text


def docx(body: str, prolog: str = "") -> bytes:
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        xml = f'{prolog}<w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>'
        archive.writestr("word/document.xml", xml)
    return buffer.getvalue()


def test_normalization_unifies_persian_and_keeps_zwnj():
    assert normalize_text("كتـــاب  ي\u200f\r\n\n\nمی\u200cشود") == "کتاب ی\n\nمی\u200cشود"
    assert normalize_text("\ufee3\ufee0\ufed9") == "ملک"  # presentation forms, as found in PDFs
    assert chunk_text("مُلك") == ["ملک"]


def test_text_and_docx_extraction():
    assert extract_text("a.MD", "ساعت کاری دفتر".encode("utf-8-sig")) == "ساعت کاری دفتر"
    assert extract_text("a.txt", "ساعت کاری دفتر".encode("utf-16")) == "ساعت کاری دفتر"
    body = "<w:p><w:r><w:t>شرایط رهن و اجاره</w:t></w:r></w:p><w:p><w:r><w:t>بند دوم</w:t></w:r></w:p>"
    assert extract_text("a.docx", docx(body)) == "شرایط رهن و اجاره\n\nبند دوم"


@pytest.mark.parametrize(
    "name,data",
    [
        ("a.exe", b"x" * 50),
        ("a.txt", b"short"),
        ("a.txt", b"\x80" * 50),
        ("a.docx", b"not a zip file at all"),
        ("a.pdf", b"not a pdf file at all"),
        ("a.docx", docx("", prolog='<!DOCTYPE x [<!ENTITY a "aaaa">]>')),
        ("a.txt", b"x" * (MAX_FILE_BYTES + 1)),
        ("a.txt", b"x" * 200_001),
    ],
    ids=["type", "empty", "encoding", "docx", "pdf", "entity", "file-size", "text-size"],
)
def test_bad_uploads_are_rejected(name, data):
    with pytest.raises(ExtractionError):
        extract_text(name, data)


def test_pdf_extraction():
    stream = b"BT /F1 12 Tf 20 100 Td (Office opening hours) Tj ET"
    objects = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
        b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream),
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    pdf, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj%s endobj\n" % (number, body)
    xref = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    pdf += b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % xref
    assert extract_text("a.pdf", pdf) == "Office opening hours"


@pytest.mark.parametrize("status,attempts", [(503, 2), (429, 2), (401, 1)])
def test_embedding_retries_only_transient_failures(monkeypatch, status, attempts):
    calls = []

    async def post(_, url, **__):
        calls.append(url)
        return httpx.Response(status, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    with pytest.raises(ProviderError):
        asyncio.run(OpenAICompatibleEmbeddings("https://e.test", "k", "m", 3).embed(["x"]))
    assert len(calls) == attempts


def test_configured_llm_is_wrapped_with_the_retry_policy(monkeypatch):
    for name, value in (("LLM_PROVIDER", "openai_compatible"), ("LLM_BASE_URL", "https://l.test"),
                        ("LLM_API_KEY", "k"), ("LLM_MODEL", "m"), ("LLM_MAX_ATTEMPTS", "3")):
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    try:
        provider = get_llm_provider()
        assert isinstance(provider, RetryingLLM) and provider.policy.max_attempts == 3
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


@pytest.mark.parametrize("extra", ["audience", "visibility"])
def test_a_model_cannot_choose_its_own_audience(extra):
    executor = TOOLS.executor(("search_knowledge",), None)
    with pytest.raises(ValueError):
        asyncio.run(executor.call("search_knowledge", {"query": "xx", extra: "staff"}))
