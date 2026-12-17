import os

import psycopg
from dotenv import load_dotenv

load_dotenv()  # read .env so DATABASE_URL is available


def get_connection():
    """Open a new connection to our Neon database (give up after 10 s if it can't connect)."""
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10)