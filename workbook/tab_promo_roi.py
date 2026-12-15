"""Tab 5: Promotional ROI — withdrawn until version 2.0 of the data model.

The tab keeps its name and its place in the workbook, and prints a withdrawal
notice only: no per-promotion table and no totals (owner, 2026-12-12;
DECISIONS 2026-12-12). The Move 4 pipeline still writes results_promo_roi;
the workbook does not read it here.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl.worksheet.worksheet import Worksheet

from workbook.styles import ALIGN_LEFT, DEFAULT_BUILT_DATE, FONT_HEADER, FONT_SMALL

WITHDRAWN_NOTE = (
    "This section measures the extra sales a promotion produced. It is withdrawn until "
    "version 2.0 of the Cinderhaven data model, due in early 2027. In the current data, "
    "sales do not respond to promotions, so there is no promotion effect to measure."
)


def build_promo_roi(ws: Worksheet, db_path: Path, built_date=None) -> None:
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    for col in "BCDE":
        ws.column_dimensions[col].width = 16

    ws.merge_cells("B1:E1")
    ws["B1"] = "Promotional ROI"
    ws["B1"].font = FONT_HEADER

    ws.merge_cells("B2:E2")
    ws["B2"] = WITHDRAWN_NOTE
    ws["B2"].font = FONT_SMALL
    ws["B2"].alignment = ALIGN_LEFT
    ws.row_dimensions[2].height = 60

    ws.merge_cells("B3:E3")
    ws["B3"] = f"Built {(built_date or DEFAULT_BUILT_DATE).isoformat()}"
    ws["B3"].font = FONT_SMALL
