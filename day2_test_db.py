import os
from dotenv import load_dotenv
import psycopg

load_dotenv()  # read .env so DATABASE_URL is available

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    version = conn.execute("SELECT version();").fetchone()[0]
    print("Connected to:", version[:40])

    row = conn.execute(
        "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
    ).fetchone()
    print("pgvector version:", row[0] if row else "NOT ENABLED - run CREATE EXTENSION vector;")

    # Day 1 hand example: [3,4] vs [4,3] had similarity 0.96
    dist = conn.execute("SELECT '[3,4]'::vector <=> '[4,3]'::vector;").fetchone()[0]
    print("Cosine distance [3,4] vs [4,3]:", round(dist, 3))