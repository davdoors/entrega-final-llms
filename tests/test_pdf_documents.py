from pathlib import Path
import pytest

from app.pdf_documents import load_pdf_chunks


PDF_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "policies"
    / "equipment_procurement_manual.pdf"
)

@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [
        (500, 0),
        (1000, 0),
        (1000, 150),
    ],
)
def test_compare_chunking_configurations(chunk_size, chunk_overlap):
    chunks = load_pdf_chunks(
        file_path=PDF_PATH,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    assert chunks
    assert all(len(chunk.content) <= chunk_size for chunk in chunks)

    print(
        f"\nSize={chunk_size}, overlap={chunk_overlap}, "
        f"chunks={len(chunks)}, "
        f"total characters={sum(len(chunk.content) for chunk in chunks)}"
    )

    page_chunks = [chunk for chunk in chunks if chunk.page == 2]

    for index, chunk in enumerate(page_chunks, start=1):
        print(f"\n--- Page 2, chunk {index} ---")
        print(chunk.content)

def test_load_pdf_chunks():
    chunks = load_pdf_chunks(
        file_path=PDF_PATH,
        chunk_size=500,
        chunk_overlap=50,
    )

    assert chunks
    assert {chunk.page for chunk in chunks} == set(range(1, 7))
    assert all(chunk.source == PDF_PATH.name for chunk in chunks)
    assert all(0 < len(chunk.content) <= 1000 for chunk in chunks)

    print(f"\nTotal chunks: {len(chunks)}")

    for index, chunk in enumerate(chunks[:], start=1):
        print(
            f"\n--- Chunk {index} | "
            f"Page {chunk.page} | "
            f"{len(chunk.content)} characters ---"
        )
        print(chunk.content)