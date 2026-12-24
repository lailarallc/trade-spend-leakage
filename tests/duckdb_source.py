"""In-memory stand-in for the Postgres source, so pipeline SQL runs offline.

DuckDB speaks the Postgres dialect the pipeline queries use (DISTINCT ON,
DATE + INTERVAL, ::casts, a `raw` schema), so the real query text runs
unchanged against a few hand-built rows. DuckDB is not a declared dependency:
tests that use this module call `pytest.importorskip("duckdb")` and skip when
it is absent. tests.yml installs it, so they run on GitHub.
"""

from __future__ import annotations


class _DictCursor:
    """psycopg2 RealDictCursor shape: execute(sql), fetchall() -> list[dict]."""

    def __init__(self, con):
        self._con = con
        self._rows: list[dict] = []

    def execute(self, sql, params=None):
        if params:
            raise NotImplementedError("parameterised SQL is not needed by these tests")
        rel = self._con.execute(sql)
        cols = [d[0] for d in rel.description]
        self._rows = [dict(zip(cols, r)) for r in rel.fetchall()]

    def fetchall(self):
        return self._rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class DuckSource:
    """Wraps a duckdb connection; `cursor()` ignores psycopg2's cursor_factory."""

    def __init__(self, duckdb_module):
        self.con = duckdb_module.connect(":memory:")
        self.con.execute("CREATE SCHEMA raw")
        self.con.execute("CREATE SCHEMA public_intermediate")
        self.con.execute("CREATE MACRO to_jsonb(x) AS to_json(x)")  # Postgres's name for it

    def cursor(self, cursor_factory=None):
        return _DictCursor(self.con)

    def load(self, table: str, ddl: str, rows: list[tuple], schema: str = "raw") -> None:
        """Create <schema>.<table> from a column DDL string and insert rows."""
        self.con.execute(f"CREATE TABLE {schema}.{table} ({ddl})")
        if rows:
            marks = ", ".join("?" for _ in rows[0])
            self.con.executemany(f"INSERT INTO {schema}.{table} VALUES ({marks})", rows)
