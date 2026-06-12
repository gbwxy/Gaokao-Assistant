from contextlib import contextmanager

from psycopg import connect
from psycopg.rows import dict_row

from .settings import settings


@contextmanager
def db():
    conn = connect(settings.database_url, row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def fetch_all(query: str, params: tuple | dict | None = None):
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()


def fetch_one(query: str, params: tuple | dict | None = None):
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()


def execute(query: str, params: tuple | dict | None = None):
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            try:
                return cur.fetchone()
            except Exception:
                return None
