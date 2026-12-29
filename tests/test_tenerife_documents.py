"""Comprobaciones locales de la fuente utilizada en la entrega."""
from pathlib import Path

from pypdf import PdfReader

from app.pdf_documents import load_pdf_chunks

GUIDE = Path(__file__).resolve().parents[1] / "data" / "TENERIFE.pdf"


def test_tenerife_chunks_preserve_source_and_page():
    reader = PdfReader(GUIDE)
    chunks = load_pdf_chunks(GUIDE, chunk_size=1000, chunk_overlap=150)
    expected_pages = {
        number for number, page in enumerate(reader.pages, start=1)
        if (page.extract_text() or "").strip()
    }
    assert {chunk.page for chunk in chunks} == expected_pages
    assert all(chunk.source == "TENERIFE.pdf" for chunk in chunks)
    assert all(0 < len(chunk.content) <= 1000 for chunk in chunks)
    assert any("Santa Cruz" in chunk.content for chunk in chunks)
