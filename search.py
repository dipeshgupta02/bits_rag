import re
import sys

from psycopg.rows import dict_row

from db import get_connection
from embedder import embed_one, to_pgvector

SEARCH_SQL = """
SELECT id, course, doc_type, semester, file, page_start, page_end, text,
       1 - (embedding <=> %(q)s::vector) AS similarity
FROM chunks
WHERE (%(course)s::text IS NULL OR course = %(course)s)
ORDER BY embedding <=> %(q)s::vector
LIMIT %(k)s;
"""

# Optional 2-4 letters (CS, BITS...), then F, then exactly 3 digits. Spaces/hyphens allowed.
COURSE_PATTERN = re.compile(r"\b(?:([A-Za-z]{2,4})[\s-]*)?F[\s-]*(\d{3})\b", re.IGNORECASE)


def get_known_courses(conn):
    """Ask the database which courses we have documents for."""
    return [row[0] for row in conn.execute("SELECT DISTINCT course FROM chunks;")]


def detect_course(question, known_courses):
    """'csf213', 'CS F213', 'is F213' -> 'CS F213'. No course code -> None."""
    match = COURSE_PATTERN.search(question)
    if not match:
        return None
    prefix, number = match.groups()

    if prefix and f"{prefix.upper()} F{number}" in known_courses:
        return f"{prefix.upper()} F{number}"              # exact match, e.g. "CS F213"

    same_number = [c for c in known_courses if c.endswith(f"F{number}")]
    if len(same_number) == 1:
        return same_number[0]                             # "what is F213..." -> "CS F213"

    # A course we have no documents for (e.g. CS F111): return it anyway,
    # so the search finds nothing instead of answering from the wrong course.
    return f"{prefix.upper()} F{number}" if prefix else f"F{number}"


def search(question, k=5, use_filter=True):
    """Return the k chunks closest to the question (only from the asked course, if filtering)."""
    query_vector = to_pgvector(embed_one(question))
    with get_connection() as conn:
        course = detect_course(question, get_known_courses(conn)) if use_filter else None
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(SEARCH_SQL, {"q": query_vector, "course": course, "k": k})
            return cur.fetchall()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    with get_connection() as conn:
        course = detect_course(question, get_known_courses(conn))
    print(f"Question: {question}")
    print(f"Detected course: {course}\n")

    results = search(question)
    if not results:
        print("No chunks found (we have no documents for that course).")
    for rank, row in enumerate(results, start=1):
        pages = (str(row["page_start"]) if row["page_start"] == row["page_end"]
                 else f"{row['page_start']}-{row['page_end']}")
        print(f"{rank}. #{row['id']:<3} similarity={row['similarity']:.3f}  "
              f"{row['file']:22} p.{pages}")
        print(f"      {row['text'][:110]}...")