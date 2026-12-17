"""Connection helpers for the trade spend pipeline.

Two connections:
  source_conn() — read-only to Cinderhaven Postgres on Fly.io (never write)
  results_conn() — read-write to data/results.db (pipeline output)
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import psycopg2

from pipeline import prod_guard

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DB = ROOT / "data" / "results.db"


def _load_dotenv(path=ROOT / ".env"):
    """Load the repo's gitignored .env; variables already set (CI) win.

    Called where the pipeline connects, not on import, so the tests'
    DATABASE_URL skip switches still read only the real environment.
    """
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, sep, val = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                os.environ.setdefault(key.strip(), val.strip().strip("'\""))


@contextmanager
def source_conn():
    """Read-only connection to the Cinderhaven Postgres database on Fly.io.

    Requires DATABASE_URL in the repo's .env (or the environment) set to
    the cinderhaven-data-platform connection string.  Raises RuntimeError if DATABASE_URL is not set.
    Never writes — callers must not issue DML.
    """
    _load_dotenv()
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set.\n"
            "Put it in this repo's gitignored .env (copy .env.example)."
        )
    prod_guard.check(database_url)  # refuses a fly tunnel to production
    conn = psycopg2.connect(database_url)
    conn.set_session(readonly=True, autocommit=True)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def results_conn():
    """Read-write connection to results.db.  Creates the file if absent."""
    RESULTS_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(RESULTS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
