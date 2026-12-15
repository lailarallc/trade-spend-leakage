"""Move 5 (Accrual Reconciliation) is withdrawn until data model v2.0.

Owner ruling 2026-12-12 (Option A; DECISIONS 2026-12-12): in the current data
the rate card and the retailer invoices are not built on the same sales, so any
accrued-versus-actual gap describes the generator, not trade management. The
dashboard section, the workbook tab and the Summary block print the owner's
withdrawal wording and no Move 5 figure. These tests pin the exact wording and
assert that no chart, table or dollar figure comes back.
"""

from __future__ import annotations

import sqlite3
from io import BytesIO
from pathlib import Path

from dash import dcc
from openpyxl import load_workbook

from app import layout
from workbook.generator import generate_workbook
from workbook.styles import TAB_NAMES

ROOT = Path(__file__).resolve().parent.parent
CANON_DB = ROOT / "data" / "results.db"

PAGE_INTRO = (
    "This section compares the trade a brand expects to pay under its rate card with "
    "the trade retailers take. It is withdrawn until version 2.0 of the Cinderhaven "
    "data model, due in early 2027. In the current data the rate card and the retailer "
    "invoices are not built on the same sales, so a gap between them would describe "
    "how the data was generated and say nothing about how trade was managed."
)
PAGE_FOOTNOTE = (
    "In version 2.0, trade accrues at the rate card on invoiced sales, and retailer "
    "settlements are measured against it."
)
WORKBOOK_B2 = (
    "Withdrawn until version 2.0 of the Cinderhaven data model, due in early 2027. "
    "In the current data the rate card and the retailer invoices are not built on the "
    "same sales, so a gap between them would describe how the data was generated."
)
SUMMARY_LINE = "Withdrawn until version 2.0 of the data model (see Accrual tab)."


def _walk(node):
    yield node
    children = getattr(node, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            yield from _walk(c)
    elif children is not None and not isinstance(children, str):
        yield from _walk(children)


def _texts(node) -> list[str]:
    return [n.children for n in _walk(node) if isinstance(getattr(n, "children", None), str)]


# ---------------------------------------------------------------------------
# Dashboard section
# ---------------------------------------------------------------------------

def test_page_section_prints_owner_wording_exactly_when_withdrawn():
    texts = _texts(layout._section_accrual())
    assert PAGE_INTRO in texts
    assert PAGE_FOOTNOTE in texts


def test_page_section_has_no_chart_or_dollar_figure_when_withdrawn():
    section = layout._section_accrual()
    assert not any(isinstance(n, dcc.Graph) for n in _walk(section))
    # Exact text set: a restored table, figure or extra note adds text and fails.
    assert sorted(_texts(section)) == sorted(["05", "Accrual Reconciliation", PAGE_INTRO, PAGE_FOOTNOTE])


def test_full_page_keeps_section_but_drops_chart_when_withdrawn():
    # Some components carry pattern-matching (dict) ids; only string ids matter here.
    ids = {i for n in _walk(layout.create_layout()) if isinstance(i := getattr(n, "id", None), str)}
    assert "section-accrual" in ids
    assert "accrual-chart" not in ids


# ---------------------------------------------------------------------------
# Workbook: Accrual tab and Summary block
# ---------------------------------------------------------------------------

def _workbook():
    return load_workbook(BytesIO(generate_workbook(CANON_DB)))


def test_accrual_tab_holds_only_title_notice_and_date_when_withdrawn():
    ws = _workbook()["Accrual Reconciliation"]
    assert ws["B2"].value == WORKBOOK_B2
    filled = {c.coordinate for row in ws.iter_rows() for c in row if c.value is not None}
    assert filled == {"B1", "B2", "B3"}  # no monthly table, totals or note row
    assert not ws.tables


def test_summary_shows_withdrawal_line_and_no_totals_when_withdrawn():
    ws = _workbook()[TAB_NAMES[0]]
    rows = [[c.value for c in row] for row in ws.iter_rows()]
    start = next(i for i, r in enumerate(rows) if "05  Accrual Reconciliation" in r)
    end = next(i for i in range(start + 1, len(rows)) if "Navigate to:" in rows[i])
    block = [v for r in rows[start + 1:end] for v in r if v is not None]
    assert block == [SUMMARY_LINE], f"Move 5 Summary block holds {block}"


def test_accrual_tab_shows_no_figures_when_results_accrual_still_has_rows(tmp_path):
    # The pipeline still writes results_accrual; its rows must not leak into the
    # tab. Copy the committed db and confirm it really carries accrual rows.
    db = tmp_path / "results.db"
    db.write_bytes(CANON_DB.read_bytes())
    with sqlite3.connect(db) as conn:
        n_rows = conn.execute("SELECT COUNT(*) FROM results_accrual").fetchone()[0]
    assert n_rows > 0, "fixture must carry accrual rows for this test to mean anything"
    ws = load_workbook(BytesIO(generate_workbook(db)))["Accrual Reconciliation"]
    numbers = [c.value for row in ws.iter_rows() for c in row if isinstance(c.value, (int, float))]
    assert numbers == [], f"Accrual tab printed figures: {numbers}"
