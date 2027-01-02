"""Tests for pipeline.move3_leakage — leakage detection functions."""

import os

import pandas as pd
import pytest

from pipeline.move3_leakage import (
    _INSTANCE_COLS,
    _empty_instances,
    detect_double_dips,
    detect_ghost_promos,
    detect_rate_discrepancies,
    detect_unauthorized,
    _apply_precedence,
    _build_summary,
)

_LIVE = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set — skipping live Postgres test",
)


# ---------------------------------------------------------------------------
# Empty-result consistency — no live data required
# ---------------------------------------------------------------------------

def test_empty_instances_has_correct_columns():
    df = _empty_instances()
    assert list(df.columns) == _INSTANCE_COLS


def test_build_summary_from_empty_instances_returns_four_rows():
    df = _build_summary(_empty_instances())
    assert len(df) == 4
    assert set(df["leakage_type"]) == {
        "double_funded", "ghost_promo", "rate_discrepancy", "unauthorized"
    }


def test_build_summary_zero_dollars_when_no_instances():
    df = _build_summary(_empty_instances())
    assert (df["dollar_total"] == 0.0).all()
    assert (df["instance_count"] == 0).all()


# ---------------------------------------------------------------------------
# Column consistency — all detection functions return _INSTANCE_COLS
# ---------------------------------------------------------------------------

@_LIVE
def test_detect_double_dips_returns_instance_cols(live_conn):
    df = detect_double_dips(live_conn)
    assert list(df.columns) == _INSTANCE_COLS


@_LIVE
def test_detect_ghost_promos_returns_instance_cols(live_conn):
    df = detect_ghost_promos(live_conn)
    assert list(df.columns) == _INSTANCE_COLS


@_LIVE
def test_detect_rate_discrepancies_returns_instance_cols_even_if_empty(live_conn):
    df = detect_rate_discrepancies(live_conn)
    assert list(df.columns) == _INSTANCE_COLS


@_LIVE
def test_detect_unauthorized_returns_instance_cols(live_conn):
    df = detect_unauthorized(live_conn)
    assert list(df.columns) == _INSTANCE_COLS


# ---------------------------------------------------------------------------
# Happy-path counts against live data
# ---------------------------------------------------------------------------

@_LIVE
def test_detect_double_dips_returns_rows(live_conn):
    df = detect_double_dips(live_conn)
    assert len(df) > 0, "Expected double-dip instances — check raw.retailer_deductions + promotions"
    assert (df["leakage_type"] == "double_funded").all()
    assert (df["classification"] == "Recoverable").all()
    assert df["actual_amount"].gt(0).all()


@_LIVE
def test_detect_ghost_promos_are_reallocatable(live_conn):
    # None is a real answer: on the platform's 2026-12 data every billback has a promotion behind it.
    df = detect_ghost_promos(live_conn)
    assert (df["leakage_type"] == "ghost_promo").all()
    assert (df["classification"] == "Reallocatable").all()
    assert df["promo_id"].isna().all(), "Ghost promos should have no matching promo_id"


@_LIVE
def test_detect_rate_discrepancies_handles_zero_results_without_error(live_conn):
    df = detect_rate_discrepancies(live_conn)
    # Result may be 0 rows — that's valid. Just assert no exception and correct shape.
    assert list(df.columns) == _INSTANCE_COLS


@_LIVE
def test_detect_unauthorized_finds_pricing_error_type(live_conn):
    df = detect_unauthorized(live_conn)
    assert len(df) > 0, "Expected pricing_error deductions in unauthorized bucket"
    assert (df["leakage_type"] == "unauthorized").all()
    assert (df["classification"] == "Recoverable").all()


# ---------------------------------------------------------------------------
# Summary integration
# ---------------------------------------------------------------------------

@_LIVE
def test_summary_dollar_totals_match_instance_sums(live_conn):
    from pipeline.move3_leakage import _build_summary
    import pandas as pd
    dfs = [
        detect_double_dips(live_conn),
        detect_ghost_promos(live_conn),
        detect_rate_discrepancies(live_conn),
        detect_unauthorized(live_conn),
    ]
    instances = _apply_precedence(pd.concat(dfs, ignore_index=True))
    summary = _build_summary(instances)
    for _, row in summary.iterrows():
        sub = instances[instances["leakage_type"] == row["leakage_type"]]
        expected = float(sub["actual_amount"].sum())
        assert abs(row["dollar_total"] - expected) < 0.01, (
            f"{row['leakage_type']}: summary ${row['dollar_total']:.2f} "
            f"!= instance sum ${expected:.2f}"
        )


# ---------------------------------------------------------------------------
# retailer_id format consistency — guards against the cross-table join bug
#
# See: docs/solutions/logic-errors/retailer-id-format-mismatch-join-produces-wrong-leakage-2026-06-01.md
# Both raw.promotions and raw.retailer_deductions must use the same retailer_id
# format. A format divergence causes the direct joins in detect_double_dips,
# detect_ghost_promos, and detect_rate_discrepancies to silently return 0 rows.
# ---------------------------------------------------------------------------

@_LIVE
def test_promotions_and_deductions_use_same_retailer_id_format(live_conn):
    """raw.promotions and raw.retailer_deductions must write retailer_id the same way.

    A retailer with deductions and no promotions is real (Costco, on the platform's
    2026-12 data), so only the other direction fails. If this fails, a format divergence has been introduced and the cross-table joins
    in move3_leakage.py will silently produce wrong results.
    """
    with live_conn.cursor() as cur:
        cur.execute("SELECT DISTINCT retailer_id FROM raw.promotions")
        promo_ids = {row[0] for row in cur.fetchall()}
        cur.execute("SELECT DISTINCT retailer_id FROM raw.retailer_deductions")
        deduction_ids = {row[0] for row in cur.fetchall()}

    only_in_promos = promo_ids - deduction_ids
    assert promo_ids and not only_in_promos, (
        f"retailer_id mismatch between tables — "
        f"only in promotions: {sorted(only_in_promos)}. "
        "Cross-table joins in move3_leakage.py will return wrong results."
    )


# ---------------------------------------------------------------------------
# SKU match and double_funded / rate_discrepancy precedence — the real
# detection SQL, run on DuckDB against hand-built rows.
#
#   D1  order O1 (sku A)  $50   -> off-invoice promo on A: double_funded
#   D2  order O2 (sku B)  $500  -> promos are on A only: SKU mismatch, neither
#   D3  order O1 (sku A)  $500  -> off-invoice A AND scan_down A ($100): both
#                                   match; precedence keeps double_funded only
#   D4  order O3 (sku C)  $300  -> scan_down promo on C ($100): rate only
#   D5  no order_id       $500  -> no SKU to match: neither
#   PA and PA2 are both off-invoice promos on A, so the double-funded promo_id
#   must be picked deterministically (lowest promo_id).
# ---------------------------------------------------------------------------

@pytest.fixture
def leakage_source():
    duckdb = pytest.importorskip("duckdb")
    from tests.duckdb_source import DuckSource

    src = DuckSource(duckdb)
    src.load(
        "promotions",
        "promo_id TEXT, sku TEXT, retailer_id TEXT, start_week DATE, "
        "end_week DATE, promo_cost DECIMAL(10,2), funding_mechanism TEXT",
        [
            ("PA", "A", "RET-KROGER", "2025-03-01", "2025-03-15", 100.00, "off_invoice"),
            ("PA2", "A", "RET-KROGER", "2025-03-01", "2025-03-15", 90.00, "off_invoice"),
            ("PS", "A", "RET-KROGER", "2025-03-01", "2025-03-15", 100.00, "scan_down"),
            ("PC", "C", "RET-KROGER", "2025-03-01", "2025-03-15", 100.00, "scan_down"),
        ],
    )
    src.load(
        "retailer_order_lines",
        "order_id TEXT, sku TEXT",
        [("O1", "A"), ("O2", "B"), ("O3", "C")],
    )
    src.load(
        "retailer_deductions",
        "deduction_id TEXT, retailer_id TEXT, order_id TEXT, "
        "deduction_type TEXT, amount DECIMAL(10,2), deduction_date DATE",
        [
            ("D1", "RET-KROGER", "O1", "promo_billback", 50.00, "2025-03-20"),
            ("D2", "RET-KROGER", "O2", "promo_billback", 500.00, "2025-03-20"),
            ("D3", "RET-KROGER", "O1", "promo_billback", 500.00, "2025-03-20"),
            ("D4", "RET-KROGER", "O3", "promo_billback", 300.00, "2025-03-20"),
            ("D5", "RET-KROGER", None, "promo_billback", 500.00, "2025-03-20"),
        ],
    )
    return src


def test_a_planted_billback_with_no_promotion_is_one_ghost(leakage_source):
    leakage_source.con.execute("""
        INSERT INTO raw.retailer_deductions VALUES
        ('G1', 'RET-KROGER', 'O1', 'promo_billback', 75.00, '2025-08-01'),  -- months after every promotion
        ('S1', 'RET-KROGER', 'O1', 'short_ship', 75.00, '2025-08-01')       -- not a billback
    """)
    df = detect_ghost_promos(leakage_source)
    assert list(df["deduction_id"]) == ["G1"]
    assert list(df["classification"]) == ["Reallocatable"] and df["promo_id"].isna().all()


def test_double_funded_requires_promo_sku_on_deduction_order(leakage_source):
    ids = set(detect_double_dips(leakage_source)["deduction_id"])
    assert ids == {"D1", "D3"}, (
        f"double_funded should match on SKU via the deduction's order lines; got {sorted(ids)}"
    )


def test_rate_discrepancy_requires_promo_sku_on_deduction_order(leakage_source):
    ids = set(detect_rate_discrepancies(leakage_source)["deduction_id"])
    assert ids == {"D3", "D4"}, (
        f"rate_discrepancy should match on SKU via the deduction's order lines; got {sorted(ids)}"
    )


def test_billback_counts_once_as_double_funded_when_it_also_exceeds_rate(leakage_source):
    instances = _apply_precedence(pd.concat(
        [detect_double_dips(leakage_source), detect_rate_discrepancies(leakage_source)],
        ignore_index=True,
    ))
    by_id = instances.groupby("deduction_id")["leakage_type"].apply(sorted).to_dict()
    assert by_id == {
        "D1": ["double_funded"],
        "D3": ["double_funded"],
        "D4": ["rate_discrepancy"],
    }, f"each billback must land in exactly one category; got {by_id}"


def test_double_funded_promo_id_is_deterministic_when_two_off_invoice_promos_match(
    leakage_source,
):
    df = detect_double_dips(leakage_source).set_index("deduction_id")
    assert df.loc["D1", "promo_id"] == "PA" and df.loc["D3", "promo_id"] == "PA", (
        f"tie between PA and PA2 must resolve to the lowest promo_id; got {df['promo_id'].to_dict()}"
    )


def test_billback_is_unclassified_when_it_matches_retailer_and_date_but_no_sku(
    leakage_source,
):
    """D2 (SKU mismatch) and D5 (no order) fall in no bucket: ghost stays
    retailer + date, and the SKU rules reject them (DECISIONS 2026-12-12)."""
    ghost = set(detect_ghost_promos(leakage_source)["deduction_id"])
    double = set(detect_double_dips(leakage_source)["deduction_id"])
    rate = set(detect_rate_discrepancies(leakage_source)["deduction_id"])
    for ded in ("D2", "D5"):
        assert ded not in ghost | double | rate, (
            f"{ded} should be unclassified; ghost={sorted(ghost)} "
            f"double={sorted(double)} rate={sorted(rate)}"
        )


def test_precedence_keeps_rate_discrepancy_when_no_double_funded_match():
    rows = pd.DataFrame({
        "leakage_type": ["rate_discrepancy", "ghost_promo"],
        "deduction_id": ["X1", "X2"],
    })
    out = _apply_precedence(rows)
    assert list(out["deduction_id"]) == ["X1", "X2"]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def live_conn():
    from dotenv import load_dotenv
    load_dotenv()
    from pipeline.db import source_conn
    with source_conn() as conn:
        yield conn


def test_renamed_operational_types_are_not_called_unauthorized():
    from pipeline.move3_leakage import _KNOWN_TYPES
    assert {"short_ship", "late_otif", "damaged_unsaleables", "spoilage_shortdated",
            "label_pallet_asn", "receiving_miscount", "overage"} <= _KNOWN_TYPES
