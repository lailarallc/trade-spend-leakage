"""The page and the workbook present checks, not findings (owner, 2026-12-12).

The demo data's promotions, orders and deductions are drawn independently of
sales, so the leakage headline ("$… of trade-spend leakage found") is replaced
by the owner's headline, and a note says the figures are not findings. These
tests pin the exact wording in both deliverables.
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from app import layout
from workbook.generator import generate_workbook
from workbook.styles import TAB_NAMES

CANON_DB = Path(__file__).resolve().parent.parent / "data" / "results.db"

HEADLINE = "Checks for trade-spend leakage, shown on synthetic data"
NOTE = (
    "About this data: Cinderhaven is a synthetic dataset. In its current version, "
    "promotions, orders and deductions are generated independently of sales. The "
    "sections below show how each check works. Their dollar figures are not findings "
    "about trade performance. Version 2.0 of the data model, due in early 2027, ties "
    "promotions and deductions to sales."
)


def _texts(node) -> list[str]:
    out, stack = [], [node]
    while stack:
        n = stack.pop()
        ch = getattr(n, "children", None)
        if isinstance(ch, str):
            out.append(ch)
        elif isinstance(ch, (list, tuple)):
            stack.extend(ch)
        elif ch is not None:
            stack.append(ch)
    return out


def test_page_header_prints_owner_headline_and_note_when_built():
    texts = _texts(layout._brand_header())
    assert HEADLINE in texts
    assert NOTE in texts


def test_page_header_claims_no_leakage_found_when_built():
    header = " ".join(_texts(layout._brand_header()))
    assert "found" not in header
    assert not re.search(r"\$\d", header), "header must not quote a dollar figure"


def test_workbook_summary_prints_owner_headline_and_note_when_built():
    ws = load_workbook(BytesIO(generate_workbook(CANON_DB)))[TAB_NAMES[0]]
    assert ws["B2"].value == HEADLINE
    assert ws["B5"].value == NOTE
