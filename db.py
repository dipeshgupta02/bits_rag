import os

import psycopg
from dotenv import load_dotenv

load_dotenv()  # read .env so DATABASE_URL is available


def get_connection():
    """Open a new connection to our Neon database."""
    return psycopg.connect(os.environ["DATABASE_URL"])