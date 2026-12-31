"""The leakage note: shown on the page and in the workbook, and true of the data."""

import sqlite3
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from app import layout
from app.db import get_leakage_summary
from app.labels import LEAKAGE_NOTE
from workbook.generator import generate_workbook

CANON_DB = Path(__file__).resolve().parent.parent / "data" / "results.db"


def test_note_sits_under_the_leakage_table_on_the_page():
    children = layout._section_leakage(get_leakage_summary()).children
    at = next(i for i, c in enumerate(children) if getattr(c, "id", None) == "leakage-ledger-container")
    assert children[at + 1].children == LEAKAGE_NOTE


def test_note_is_on_the_workbooks_leakage_tab():
    wb = load_workbook(BytesIO(generate_workbook(CANON_DB)))
    assert any(c.value == LEAKAGE_NOTE for row in wb["Leakage Detection"].iter_rows() for c in row)


def test_notes_dates_match_the_published_data():
    conn = sqlite3.connect(CANON_DB)
    try:
        first, last = conn.execute("SELECT MIN(period), MAX(period) FROM results_leakage_instances").fetchone()
    finally:
        conn.close()
    assert first.startswith("2023-01")
    assert last == "2026-01-01"
