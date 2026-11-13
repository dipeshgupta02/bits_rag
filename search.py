import sys

from psycopg.rows import dict_row

from db import get_connection
from embedder import embed_one, to_pgvector

SEARCH_SQL = """
SELECT id, course, file, page_start, page_end, text,
       1 - (embedding <=> %(q)s::vector) AS similarity
FROM chunks
ORDER BY embedding <=> %(q)s::vector
LIMIT %(k)s;
"""


def search(question, k=5):
    """Return the k chunks whose meaning is closest to the question."""
    query_vector = to_pgvector(embed_one(question))
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(SEARCH_SQL, {"q": query_vector, "k": k})
            return cur.fetchall()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    print(f"Question: {question}\n")
    for rank, row in enumerate(search(question), start=1):
        pages = (str(row["page_start"]) if row["page_start"] == row["page_end"]
                 else f"{row['page_start']}-{row['page_end']}")
        print(f"{rank}. #{row['id']:<3} similarity={row['similarity']:.3f}  "
              f"{row['file']:22} p.{pages}")
        print(f"      {row['text'][:110]}...")