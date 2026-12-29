from dataclasses import dataclass
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader


@dataclass(frozen=True)
class PdfChunk:
    content: str
    source: str
    page: int


def load_pdf_chunks(
    file_path: Path,
    *,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[PdfChunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", " ", ""],
    )

    reader = PdfReader(file_path)
    chunks: list[PdfChunk] = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if not text.strip():
            continue

        for content in splitter.split_text(text):
            chunks.append(
                PdfChunk(
                    content=content,
                    source=file_path.name,
                    page=page_number,
                )
            )

    return chunks