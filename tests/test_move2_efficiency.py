"""Tests for pipeline.move2_efficiency — trade spend efficiency pipeline.

Offline tests build a real SQLite results_net_revenue and a fake Postgres
source (no promo rows) so compute_efficiency runs without DATABASE_URL. The
key behavioural guard: trade_spend_pct is TOTAL trade spend (structural
rate-card spend + operational deductions) over gross revenue — not a
structural-only rate. The metric is labelled accordingly in the UI and
workbook; a benchmark against a structural-only average would be apples to
oranges.
"""

import os
import sqlite3

import pytest

from pipeline.move2_efficiency import (
    _SLUG_TO_DISPLAY,
    compute_efficiency,
)

_LIVE = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set — skipping live Postgres test",
)


# ---------------------------------------------------------------------------
# Fake psycopg2 source returning no promo rows.
# ---------------------------------------------------------------------------

class _FakeCursor:
    def execute(self, sql):
        pass

    def fetchall(self):
        return []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _FakeSource:
    def cursor(self, cursor_factory=None):
        return _FakeCursor()


@pytest.fixture
def net_revenue_db(tmp_path):
    """results.db with a single Move 1 row for Kroger (total trade spend)."""
    path = tmp_path / "results.db"
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE results_net_revenue (
            retailer TEXT, gross_revenue REAL, trade_spend REAL,
            net_revenue REAL, net_to_gross_ratio REAL
        )
        """
    )
    # Kroger: gross 6,660,048.33, total trade spend 723,912.413 (matches the
    # baked results.db). trade_spend here is structural + operational.
    conn.execute(
        "INSERT INTO results_net_revenue VALUES (?,?,?,?,?)",
        ("Kroger", 6660048.33, 723912.413, 5936135.917, 0.8913052312639),
    )
    conn.commit()
    yield conn
    conn.close()


# ---------------------------------------------------------------------------
# The metric is TOTAL trade spend / gross, not structural-only.
# ---------------------------------------------------------------------------

def test_trade_spend_pct_is_total_trade_spend_over_gross(net_revenue_db):
    df = compute_efficiency(_FakeSource(), net_revenue_db)
    row = df[df["retailer"] == "Kroger"].iloc[0]
    expected = row["trade_spend"] / row["gross_revenue"]
    assert row["trade_spend_pct"] == pytest.approx(expected)
    # And that total trade spend is exactly what Move 1 wrote (not a subset).
    assert row["trade_spend"] == pytest.approx(723912.413)


def test_efficiency_has_expected_columns(net_revenue_db):
    df = compute_efficiency(_FakeSource(), net_revenue_db)
    expected = {
        "retailer", "trade_spend_pct", "trade_spend", "gross_revenue",
        "total_promo_cost", "promo_period_revenue", "revenue_per_promo_dollar",
        "lift_measurable",
    }
    assert expected.issubset(set(df.columns))


def test_lift_not_measurable_without_promo_data(net_revenue_db):
    df = compute_efficiency(_FakeSource(), net_revenue_db)
    row = df[df["retailer"] == "Kroger"].iloc[0]
    assert int(row["lift_measurable"]) == 0


def test_empty_net_revenue_raises(tmp_path):
    path = tmp_path / "empty.db"
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE results_net_revenue (
            retailer TEXT, gross_revenue REAL, trade_spend REAL,
            net_revenue REAL, net_to_gross_ratio REAL
        )
        """
    )
    conn.commit()
    with pytest.raises(ValueError, match="results_net_revenue is empty"):
        compute_efficiency(_FakeSource(), conn)
    conn.close()


# ---------------------------------------------------------------------------
# Slug mapping — Kroger is a first-class retailer, not folded into regional.
# ---------------------------------------------------------------------------

def test_kroger_slug_maps_to_display_name():
    assert _SLUG_TO_DISPLAY["RET-KROGER"] == "Kroger"


def test_regional_is_distinct_from_named_retailers():
    assert _SLUG_TO_DISPLAY["RET-REGIONAL"] == "Regional Group"
    named = {"Walmart", "Costco", "Kroger", "Whole Foods", "Sprouts"}
    assert named.issubset(set(_SLUG_TO_DISPLAY.values()))


# ---------------------------------------------------------------------------
# Promo-period revenue grain — the real query, run on DuckDB.
# scan_data is one row per (sku, store, week). Each promotion covers one SKU:
# only that SKU's rows in its promo weeks count, once each even when two
# promotions on the same SKU overlap. Other SKUs in the store-week do not.
# ---------------------------------------------------------------------------

@pytest.fixture
def promo_source():
    duckdb = pytest.importorskip("duckdb")
    from tests.duckdb_source import DuckSource

    src = DuckSource(duckdb)
    src.load("stores", "store_id TEXT, chain_name TEXT",
             [("S1", "Kroger"), ("S2", "Kroger"), ("W1", "Walmart")])
    # Two overlapping Kroger promotions on different SKUs, same two weeks.
    src.load(
        "promotions",
        "promo_id TEXT, sku TEXT, retailer_id TEXT, start_week DATE, "
        "end_week DATE, promo_cost DECIMAL(10,2), funding_mechanism TEXT",
        [
            ("P1", "A", "RET-KROGER", "2025-01-04", "2025-01-11", 10.00, "scan_down"),
            # B has its own window: one week, 2025-01-11 only.
            ("P2", "B", "RET-KROGER", "2025-01-11", "2025-01-11", 5.00, "scan_down"),
            # Overlaps P1 on the same SKU in week 2025-01-11.
            ("P3", "A", "RET-KROGER", "2025-01-11", "2025-01-11", 1.00, "scan_down"),
            # No cost: adds neither cost nor revenue.
            ("P4", "C", "RET-KROGER", "2025-01-04", "2025-01-04", 0.00, "scan_down"),
            # Walmart promotes A in the same weeks at its own store.
            ("P5", "A", "RET-WALMART", "2025-01-04", "2025-01-11", 4.00, "scan_down"),
        ],
    )
    src.load(
        "scan_data",
        "sku TEXT, store_id TEXT, week_ending DATE, dollars_sold DECIMAL(10,2)",
        [
            ("A", "S1", "2025-01-04", 100.00),
            ("B", "S1", "2025-01-04", 50.00),   # B outside its own window
            ("A", "S1", "2025-01-11", 10.00),
            ("B", "S1", "2025-01-11", 20.00),
            ("A", "W1", "2025-01-04", 300.00),  # Walmart store: Walmart only
            ("A", "S2", "2025-01-04", 7.00),
            ("C", "S1", "2025-01-04", 500.00),  # not promoted
            ("A", "S1", "2025-01-18", 999.00),  # outside every promo
        ],
    )
    return src


def test_promo_period_revenue_counts_only_promoted_skus_once(
    promo_source, net_revenue_db
):
    df = compute_efficiency(promo_source, net_revenue_db)
    row = df[df["retailer"] == "Kroger"].iloc[0]
    # A: 100 + 10 + 7 (the overlapping P3 week counted once); B: 20 (its 01-04
    # row is outside B's window). Not C (500, zero-cost promo), not the week
    # outside every promo (999), not the Walmart store (300).
    assert row["promo_period_revenue"] == pytest.approx(137.0), (
        "promo-period revenue must count each promoted SKU's rows once, "
        f"got {row['promo_period_revenue']}"
    )


def test_revenue_per_promo_dollar_uses_promoted_sku_revenue(
    promo_source, net_revenue_db
):
    df = compute_efficiency(promo_source, net_revenue_db)
    row = df[df["retailer"] == "Kroger"].iloc[0]
    assert row["total_promo_cost"] == pytest.approx(16.0)
    assert row["revenue_per_promo_dollar"] == pytest.approx(137.0 / 16.0)


def test_each_retailer_counts_only_its_own_stores(promo_source, net_revenue_db):
    net_revenue_db.execute(
        "INSERT INTO results_net_revenue VALUES (?,?,?,?,?)",
        ("Walmart", 1000.0, 100.0, 900.0, 0.9),
    )
    df = compute_efficiency(promo_source, net_revenue_db).set_index("retailer")
    assert df.loc["Walmart", "promo_period_revenue"] == pytest.approx(300.0)
    assert df.loc["Walmart", "total_promo_cost"] == pytest.approx(4.0)


# ---------------------------------------------------------------------------
# Live integration
# ---------------------------------------------------------------------------

@_LIVE
def test_compute_efficiency_shape_live(live_conn, results_db_conn):
    df = compute_efficiency(live_conn, results_db_conn)
    assert not df.empty
    assert (df["trade_spend_pct"] >= 0).all()
    # trade_spend_pct must equal total trade_spend / gross for every retailer.
    recomputed = df["trade_spend"] / df["gross_revenue"]
    assert (df["trade_spend_pct"] - recomputed).abs().max() < 1e-9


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


@pytest.fixture(scope="module")
def results_db_conn():
    from pipeline.db import results_conn
    with results_conn() as conn:
        yield conn
