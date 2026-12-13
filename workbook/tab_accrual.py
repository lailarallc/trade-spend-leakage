"""Tab 6: Accrual Reconciliation — withdrawn until version 2.0 of the data model.

The tab keeps its name and its place in the workbook, and prints a withdrawal
notice only: no monthly table, no totals, no variance (owner, 2026-12-12,
Option A; DECISIONS 2026-12-12). The Move 5 pipeline still writes
results_accrual; the workbook does not read it here.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl.worksheet.worksheet import Worksheet

from workbook.styles import ALIGN_LEFT, DEFAULT_BUILT_DATE, FONT_HEADER, FONT_SMALL

WITHDRAWN_NOTE = (
    "Withdrawn until version 2.0 of the Cinderhaven data model, due in early 2027. "
    "In the current data the rate card and the retailer invoices are not built on the "
    "same sales, so a gap between them would describe how the data was generated."
)


def build_accrual(ws: Worksheet, db_path: Path, built_date=None) -> None:
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    for col in "BCDE":
        ws.column_dimensions[col].width = 16

    ws.merge_cells("B1:E1")
    ws["B1"] = "Accrual Reconciliation"
    ws["B1"].font = FONT_HEADER

    ws.merge_cells("B2:E2")
    ws["B2"] = WITHDRAWN_NOTE
    ws["B2"].font = FONT_SMALL
    ws["B2"].alignment = ALIGN_LEFT
    ws.row_dimensions[2].height = 48

    ws.merge_cells("B3:E3")
    ws["B3"] = f"Built {(built_date or DEFAULT_BUILT_DATE).isoformat()}"
    ws["B3"].font = FONT_SMALL
