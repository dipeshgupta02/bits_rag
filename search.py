import re
import sys

from psycopg.rows import dict_row

from db import get_connection
from embedder import embed_one, to_pgvector

DEFAULT_MODE = "vector"   # "vector" = meaning only, "hybrid" = meaning + keywords
CANDIDATES = 20           # how many results each search method suggests before fusing

VECTOR_SQL = """
SELECT id, course, doc_type, semester, file, page_start, page_end, text,
       1 - (embedding <=> %(q)s::vector) AS similarity
FROM chunks
WHERE (%(course)s::text IS NULL OR course = %(course)s)
ORDER BY embedding <=> %(q)s::vector
LIMIT %(n)s;
"""

KEYWORD_SQL = """
SELECT id, course, doc_type, semester, file, page_start, page_end, text,
       1 - (embedding <=> %(q)s::vector) AS similarity
FROM chunks
WHERE (%(course)s::text IS NULL OR course = %(course)s)
  AND text_search @@ to_tsquery('english', %(words)s)
ORDER BY ts_rank(text_search, to_tsquery('english', %(words)s)) DESC
LIMIT %(n)s;
"""

# Optional 2-4 letters (CS, BITS...), then F, then exactly 3 digits. Spaces/hyphens allowed.
COURSE_PATTERN = re.compile(r"\b(?:([A-Za-z]{2,4})[\s-]*)?F[\s-]*(\d{3})\b", re.IGNORECASE)

# Names students actually use for the courses we have
COURSE_ALIASES = {
    "object oriented programming": "CS F213",
    "oops": "CS F213",
    "oop": "CS F213",
    "logic in computer science": "CS F214",
    "lics": "CS F214",
    "theory of computation": "CS F351",
    "toc": "CS F351",
    "operating systems": "CS F372",
    "operating system": "CS F372",
    "os": "CS F372",
    "human computer interaction": "BITS F364",
    "hci": "BITS F364",
}


def get_known_courses(conn):
    """Ask the database which courses we have documents for."""
    return [row[0] for row in conn.execute("SELECT DISTINCT course FROM chunks;")]


def detect_course(question, known_courses):
    """'csf213', 'CS F213', 'is F213', 'OOP' -> 'CS F213'. Nothing found -> None."""
    match = COURSE_PATTERN.search(question)
    if match:
        prefix, number = match.groups()
        if prefix and f"{prefix.upper()} F{number}" in known_courses:
            return f"{prefix.upper()} F{number}"          # exact match, e.g. "CS F213"
        same_number = [c for c in known_courses if c.endswith(f"F{number}")]
        if len(same_number) == 1:
            return same_number[0]                         # "what is F213..." -> "CS F213"
        # A course we have no documents for: return it, so the search finds nothing
        return f"{prefix.upper()} F{number}" if prefix else f"F{number}"

    lowered = question.lower()
    for alias, course in COURSE_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", lowered):
            return course                                 # "OOP mid-sem" -> "CS F213"
    return None


def keyword_query(question):
    """'Mid-sem weightage in CS F213?' -> 'Mid | sem | weightage | in | CS | F213'."""
    words = re.findall(r"[A-Za-z0-9]+", question)    # letters/digits only = safe for to_tsquery
    return " | ".join(words)                         # | means OR: a chunk may match any word


def reciprocal_rank_fusion(result_lists, k=60):
    """Merge several ranked lists. Being near the top of ANY list earns points."""
    scores, rows = {}, {}
    for results in result_lists:
        for rank, row in enumerate(results, start=1):
            scores[row["id"]] = scores.get(row["id"], 0) + 1 / (k + rank)
            rows[row["id"]] = row
    best_ids = sorted(scores, key=scores.get, reverse=True)
    return [rows[chunk_id] for chunk_id in best_ids]


def run_query(conn, sql, params):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def search(question, k=5, use_filter=True, mode=DEFAULT_MODE):
    """Return the k best chunks for the question."""
    with get_connection() as conn:
        course = detect_course(question, get_known_courses(conn)) if use_filter else None

        # "mid-sem in OOP" -> search for "mid-sem in OOP (CS F213)", so the question
        # matches the "CS F213 handout (...)" name tag we put on every chunk
        search_text = f"{question} ({course})" if course else question
        query_vector = to_pgvector(embed_one(search_text))
        params = {"q": query_vector, "course": course, "n": CANDIDATES}

        vector_results = run_query(conn, VECTOR_SQL, params)
        if mode == "vector":
            return vector_results[:k]

        words = keyword_query(search_text)
        keyword_results = run_query(conn, KEYWORD_SQL, {**params, "words": words}) if words else []

    return reciprocal_rank_fusion([vector_results, keyword_results])[:k]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    with get_connection() as conn:
        course = detect_course(question, get_known_courses(conn))
    print(f"Question: {question}")
    print(f"Detected course: {course}   (mode: {DEFAULT_MODE})\n")

    results = search(question)
    if not results:
        print("No chunks found (we have no documents for that course).")
    for rank, row in enumerate(results, start=1):
        pages = (str(row["page_start"]) if row["page_start"] == row["page_end"]
                 else f"{row['page_start']}-{row['page_end']}")
        print(f"{rank}. #{row['id']:<3} similarity={row['similarity']:.3f}  "
              f"{row['file']:22} p.{pages}")
        print(f"      {row['text'][:110]}...")