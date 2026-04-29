import re
from pathlib import Path
from typing import Iterator
import pdfplumber


def _clean(text: str) -> str:
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _table_to_text(table: list[list]) -> str:
    """Convert a pdfplumber table to readable text."""
    rows = []
    for row in table:
        cells = [str(c).strip() if c else "" for c in row]
        if any(cells):
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def extract_pages(pdf_path: str) -> list[dict]:
    """Return list of {page_num, text} for each page that has usable content."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text_parts = []

            raw_text = page.extract_text()
            if raw_text:
                text_parts.append(raw_text)

            tables = page.extract_tables()
            for table in tables:
                table_text = _table_to_text(table)
                if table_text and table_text not in (raw_text or ""):
                    text_parts.append(table_text)

            combined = _clean("\n\n".join(text_parts))
            if len(combined) > 80:
                pages.append({"page_num": i + 1, "text": combined})

    return pages


def chunk_pages(
    pages: list[dict],
    chunk_size: int = 800,
    overlap: int = 100,
) -> Iterator[dict]:
    """Split page texts into overlapping chunks, preserving page reference."""
    for page in pages:
        text = page["text"]
        page_num = page["page_num"]

        if len(text) <= chunk_size:
            yield {"text": text, "page_num": page_num}
            continue

        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]

            # Try to break at a sentence boundary
            boundary = max(
                chunk.rfind(". "),
                chunk.rfind(".\n"),
                chunk.rfind("\n\n"),
            )
            if boundary > chunk_size // 2:
                chunk = chunk[: boundary + 1]

            chunk = chunk.strip()
            if len(chunk) > 80:
                yield {"text": chunk, "page_num": page_num}

            start += len(chunk) - overlap
            if start >= len(text):
                break


def process_pdf(pdf_path: str, chunk_size: int = 800, overlap: int = 100) -> list[dict]:
    """Full pipeline: extract → chunk. Returns list of chunk dicts."""
    pages = extract_pages(pdf_path)
    chunks = list(chunk_pages(pages, chunk_size=chunk_size, overlap=overlap))
    for i, chunk in enumerate(chunks):
        chunk["chunk_index"] = i
    return chunks
