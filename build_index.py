from db import get_connection
from embedder import EMBEDDING_DIM, embed_texts, to_pgvector
from ingest import DATA_DIR, chunk_document, load_pdf_pages

CREATE_TABLE_SQL = f"""
CREATE TABLE chunks (
    id          INTEGER PRIMARY KEY,
    course      TEXT    NOT NULL,
    doc_type    TEXT    NOT NULL,
    file        TEXT    NOT NULL,
    semester    TEXT,
    page_start  INTEGER NOT NULL,
    page_end    INTEGER NOT NULL,
    text        TEXT    NOT NULL,
    embedding   vector({EMBEDDING_DIM}) NOT NULL,
    -- Keyword index: Postgres keeps this up to date automatically from the columns above
    text_search tsvector GENERATED ALWAYS AS (
        to_tsvector('english', course || ' ' || doc_type || ' ' || text)
    ) STORED
);
"""

INSERT_SQL = """
INSERT INTO chunks (id, course, doc_type, file, semester, page_start, page_end, text, embedding)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector);
"""


def build_chunks():
    """Same steps as ingest.py: PDFs -> pages -> chunks, numbered 0, 1, 2, ..."""
    all_chunks = []
    for pdf_path in sorted(DATA_DIR.glob("*.pdf")):
        all_chunks.extend(chunk_document(load_pdf_pages(pdf_path)))
    for i, chunk in enumerate(all_chunks):
        chunk["chunk_id"] = i
    return all_chunks

USE_HEADER = True   # False = embed raw text (baseline), True = add a "name tag"


def text_for_embedding(chunk):
    """What we actually embed. The stored text stays unchanged."""
    if USE_HEADER:
        return f"{chunk['course']} {chunk['doc_type']} ({chunk['semester']}): {chunk['text']}"
    return chunk["text"]

if __name__ == "__main__":
    chunks = build_chunks()
    print(f"1/3  Made {len(chunks)} chunks from the PDFs")

    vectors = embed_texts([text_for_embedding(c) for c in chunks])
    print(f"2/3  Embedded {len(vectors)} chunks ({len(vectors[0])} numbers each)")

    rows = [
        (c["chunk_id"], c["course"], c["doc_type"], c["file"], c["semester"],
         c["page_start"], c["page_end"], c["text"], to_pgvector(v))
        for c, v in zip(chunks, vectors)
    ]

    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS chunks;")   # start fresh every time
        conn.execute(CREATE_TABLE_SQL)
        with conn.cursor() as cur:
            cur.executemany(INSERT_SQL, rows)
        count = conn.execute("SELECT COUNT(*) FROM chunks;").fetchone()[0]

    print(f"3/3  Stored {count} chunks in the database")