"""With no promotion cost in the data, every figure that needs one says "Not in this data", never $0 (owner, 2027-01-01)."""
import sqlite3
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook

from app.charts import efficiency_chart, leakage_ledger
from app.layout import _section_efficiency, _section_leakage
from pipeline.move3_leakage import _build_summary, _empty_instances
from tests.test_workbook import _make_results_db
from workbook.generator import generate_workbook

MISSING = "Not in this data"
EFFICIENCY = pd.DataFrame([{"retailer": "Walmart", "trade_spend_pct": 0.12, "trade_spend": 1.0, "gross_revenue": 10.0, "total_promo_cost": None,
                            "promo_period_revenue": None, "revenue_per_promo_dollar": None, "lift_measurable": 0}])


def test_the_two_checks_that_need_a_cost_are_blank_and_the_other_two_still_count():
    got = _build_summary(_empty_instances(), priced=False).set_index("leakage_type")
    assert got.loc[["double_funded", "rate_discrepancy"], ["dollar_total", "instance_count"]].isna().all().all()
    assert (got.loc[["ghost_promo", "unauthorized"], ["dollar_total", "instance_count"]] == 0).all().all()


def test_the_page_names_them():
    shown = str(leakage_ledger(_build_summary(_empty_instances(), priced=False)))
    assert shown.count(MISSING) == 4 and "$0" in shown
    assert MISSING in str(efficiency_chart(EFFICIENCY).to_dict())
    assert "What the promotions cost is not in this data" in str(_section_efficiency(EFFICIENCY))


def test_the_page_says_what_each_check_is_missing():
    said = "takes its price cut, and finding a rate discrepancy takes its agreed cost"
    assert said in str(_section_leakage(_build_summary(_empty_instances(), priced=False)))
    assert said not in str(_section_leakage(_build_summary(_empty_instances(), priced=True)))


def test_the_workbook_names_them(tmp_path):
    path = tmp_path / "results.db"
    _make_results_db(path)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE results_leakage_summary SET dollar_total = NULL, instance_count = NULL")
        conn.execute("UPDATE results_trade_efficiency SET total_promo_cost = NULL, promo_period_revenue = NULL, revenue_per_promo_dollar = NULL, lift_measurable = 0")
    wb = load_workbook(BytesIO(generate_workbook(path)))
    for sheet, n in (("Leakage Detection", 2), ("Trade Spend Efficiency", 3)):
        assert sum(c.value == MISSING for row in wb[sheet].iter_rows() for c in row) == n, sheet
