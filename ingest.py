import json
import re
from pathlib import Path

import pymupdf

DATA_DIR = Path("data")
MAX_WORDS = 250      # ~330 tokens, safely under bge-small's 512 limit
OVERLAP_WORDS = 40   # ~50 tokens repeated between neighbouring chunks


# ---------- Part A: read PDFs and label them ----------

def parse_filename(pdf_path):
    """'CSF213_slides.pdf' -> ('CS F213', 'slides')"""
    match = re.match(r"^([A-Z]+)F(\d{3})_([a-z]+)\.pdf$", pdf_path.name, re.IGNORECASE)
    if not match:
        raise ValueError(f"Bad file name: {pdf_path.name} (expected like CSF213_handout.pdf)")
    prefix, number, doc_type = match.groups()
    return f"{prefix.upper()} F{number}", doc_type.lower()


def find_semester(text):
    """Find '2025-26' or '2025-2026' in text and return it as '2025-26'."""
    for match in re.finditer(r"(20\d{2})\s*[-–]\s*(?:20)?(\d{2})\b", text):
        start_year, end_yy = match.groups()
        if int(end_yy) == (int(start_year) + 1) % 100:   # 2025 -> 26 is a real academic year
            return f"{start_year}-{end_yy}"
    return "unknown"


def load_pdf_pages(pdf_path):
    """Return one dict per page: its text plus labels."""
    course, doc_type = parse_filename(pdf_path)
    doc = pymupdf.open(pdf_path)
    semester = find_semester(doc[0].get_text())

    pages = []
    for index, page in enumerate(doc):
        text = " ".join(page.get_text().split())   # squash extra spaces/newlines
        if len(text) < 20:                         # skip empty pages
            continue
        pages.append({
            "course": course,
            "doc_type": doc_type,
            "file": pdf_path.name,
            "semester": semester,
            "page": index + 1,                     # humans count pages from 1
            "text": text,
        })
    return pages


# ---------- Part B: cut pages into chunks ----------

def chunk_document(pages):
    """Pack small pages together; split big pages into overlapping windows."""
    chunks = []
    buffer_words, buffer_pages = [], []

    def save_chunk(words, first_page, last_page):
        base = pages[0]
        chunks.append({
            "course": base["course"],
            "doc_type": base["doc_type"],
            "file": base["file"],
            "semester": base["semester"],
            "page_start": first_page,
            "page_end": last_page,
            "text": " ".join(words),
        })

    def flush_buffer():
        if buffer_words:
            save_chunk(buffer_words, buffer_pages[0], buffer_pages[-1])
            buffer_words.clear()
            buffer_pages.clear()

    for page in pages:
        words = page["text"].split()

        if len(words) > MAX_WORDS:
            # Big page: cut it into overlapping windows
            flush_buffer()
            step = MAX_WORDS - OVERLAP_WORDS
            for start in range(0, len(words), step):
                save_chunk(words[start:start + MAX_WORDS], page["page"], page["page"])
                if start + MAX_WORDS >= len(words):
                    break
        else:
            # Small page: add it to the buffer, saving the buffer first if it would overflow
            if len(buffer_words) + len(words) > MAX_WORDS:
                flush_buffer()
            buffer_words.extend(words)
            buffer_pages.append(page["page"])

    flush_buffer()
    return chunks


if __name__ == "__main__":
    all_chunks = []
    for pdf_path in sorted(DATA_DIR.glob("*.pdf")):
        pages = load_pdf_pages(pdf_path)
        chunks = chunk_document(pages)
        print(f"{pdf_path.name:22} course={pages[0]['course']:10} type={pages[0]['doc_type']:8} "
              f"semester={pages[0]['semester']:8} pages={len(pages):3} -> chunks={len(chunks)}")
        all_chunks.extend(chunks)

    for i, chunk in enumerate(all_chunks):
        chunk["chunk_id"] = i

    out_path = DATA_DIR / "chunks.json"
    out_path.write_text(json.dumps(all_chunks, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTotal chunks: {len(all_chunks)} -> saved to {out_path}")