"""Move 4 (Promotional ROI) is withdrawn until data model v2.0.

Owner ruling 2026-12-12 (DECISIONS 2026-12-12): in the current data scan sales
never respond to a promotion, so promo-period revenue above baseline is noise.
The dashboard section, the workbook tab and the Summary block print the owner's
withdrawal wording and no Move 4 figure. These tests pin the exact wording and
assert that no chart, table or figure comes back.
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

NOTICE = (
    "This section measures the extra sales a promotion produced. It is withdrawn until "
    "version 2.0 of the Cinderhaven data model, due in early 2027. In the current data, "
    "sales do not respond to promotions, so there is no promotion effect to measure."
)
SUMMARY_LINE = "Withdrawn until version 2.0 of the data model (see Promotional ROI tab)."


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


def _workbook(db: Path = CANON_DB):
    return load_workbook(BytesIO(generate_workbook(db)))


def test_page_section_holds_only_heading_and_owner_notice_when_withdrawn():
    section = layout._section_promo_roi()
    assert not any(isinstance(n, dcc.Graph) for n in _walk(section))
    # Exact text set: a restored chart caption, callout or footnote adds text and fails.
    assert sorted(_texts(section)) == sorted(["04", "Promotional ROI", NOTICE])


def test_full_page_keeps_section_but_drops_chart_and_pin_store_when_withdrawn():
    ids = {i for n in _walk(layout.create_layout()) if isinstance(i := getattr(n, "id", None), str)}
    assert "section-promo-roi" in ids
    assert not ids & {"promo-roi-chart", "promo-roi-callout", "promo-roi-pin-store"}


def test_move2_footnote_no_longer_points_to_move4_when_withdrawn():
    texts = " ".join(_texts(layout.create_layout()))
    assert "See Move 4" not in texts


def test_promo_roi_tab_holds_only_title_notice_and_date_when_withdrawn():
    ws = _workbook()["Promotional ROI"]
    assert ws["B2"].value == NOTICE
    filled = {c.coordinate for row in ws.iter_rows() for c in row if c.value is not None}
    assert filled == {"B1", "B2", "B3"}
    assert not ws.tables


def test_summary_move4_block_is_only_the_withdrawal_line_when_withdrawn():
    ws = _workbook()[TAB_NAMES[0]]
    rows = [[c.value for c in row] for row in ws.iter_rows()]
    start = next(i for i, r in enumerate(rows) if "04  Promotional ROI" in r)
    end = next(i for i in range(start + 1, len(rows)) if "05  Accrual Reconciliation" in rows[i])
    block = [v for r in rows[start + 1:end] for v in r if v is not None]
    assert block == [SUMMARY_LINE], f"Move 4 Summary block holds {block}"


def test_promo_roi_tab_shows_no_figures_when_results_promo_roi_still_has_rows(tmp_path):
    db = tmp_path / "results.db"
    db.write_bytes(CANON_DB.read_bytes())
    with sqlite3.connect(db) as conn:
        n_rows = conn.execute("SELECT COUNT(*) FROM results_promo_roi").fetchone()[0]
    assert n_rows > 0, "fixture must carry promo ROI rows for this test to mean anything"
    ws = _workbook(db)["Promotional ROI"]
    numbers = [c.value for row in ws.iter_rows() for c in row if isinstance(c.value, (int, float))]
    assert numbers == [], f"Promotional ROI tab printed figures: {numbers}"


def test_no_callback_wires_promo_roi_ids_when_withdrawn():
    from dash import Dash

    from app.callbacks import register_callbacks

    app = Dash(__name__, suppress_callback_exceptions=True)
    register_callbacks(app)
    wired = " ".join(app.callback_map)
    assert "promo-roi" not in wired, f"a Move 4 callback is still registered: {wired}"
