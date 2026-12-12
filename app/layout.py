"""Dashboard layout — section-based, one section per analytical move."""

from __future__ import annotations

import pandas as pd
from dash import dcc, html

from app.charts import accrual_chart, bump_chart, efficiency_chart, leakage_ledger, promo_roi_chart
from app.components import footnote
from app.labels import display_label
from app.constants import (
    APP_SUBTITLE,
    APP_TITLE,
    CANVAS,
    CARD_TEXT,
    CONTENT_MAX_WIDTH,
    FONT_SANS,
    FONT_SERIF,
    GRIDLINE,
    INK,
    NAVY,
    NAVY_HOVER,
    RED,
    SECTION_GAP,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from app.db import (
    get_accrual,
    get_net_revenue,
    get_net_revenue_window_weeks,
    get_leakage_summary,
    get_trade_efficiency,
    get_promo_roi,
)


# ---------------------------------------------------------------------------
# Brand header
# ---------------------------------------------------------------------------


def _leakage_headline() -> str:
    """Finding-first header line, derived from results.db at startup."""
    try:
        df = get_leakage_summary()
        total = float(df["dollar_total"].sum())
        n = int(df["instance_count"].sum())
        return (
            f"${total:,.0f} of trade-spend leakage found across {n:,} instances "
            f"(2023-2025): double-funded promos, ghost promos, rate errors, and "
            f"unauthorized deductions. Below: what it costs, and which retailers "
            f"actually pay after it."
        )
    except Exception:
        return (
            "Find the money leaking out of promotions, then rerank retailers "
            "by what they actually pay."
        )


def _brand_header() -> html.Div:
    return html.Div([
        html.Div([
            html.Span("Cinderhaven", style={
                "fontFamily": FONT_SERIF,
                "fontSize": "26px",
                "fontWeight": "700",
                "color": INK,
                "letterSpacing": "-0.01em",
            }),
            html.Span("  PROVISIONS", style={
                "fontFamily": FONT_SANS,
                "fontSize": "15px",
                "fontWeight": "400",
                "color": TEXT_SECONDARY,
                "textTransform": "uppercase",
                "letterSpacing": "0.04em",
                "marginLeft": "10px",
            }),
        ]),
        html.Div(APP_TITLE, style={
            "fontFamily": FONT_SERIF,
            "fontSize": "22px",
            "fontWeight": "700",
            "color": INK,
            "marginTop": "6px",
        }),
        html.Div(APP_SUBTITLE, style={
            "fontFamily": FONT_SANS,
            "fontSize": "14px",
            "color": TEXT_SECONDARY,
            "marginTop": "2px",
        }),
        html.P(
            _leakage_headline(),
            style={
                "fontFamily": FONT_SANS,
                "fontSize": "16px",
                "color": TEXT_PRIMARY,
                "lineHeight": "1.5",
                "maxWidth": "620px",
                "marginTop": "14px",
                "marginBottom": "0",
            },
        ),
        html.Hr(style={"borderTop": f"1px solid {GRIDLINE}", "marginTop": "20px"}),
        html.Div([
            html.Button(
                "Download Workbook",
                id="btn-download-workbook",
                style={
                    "backgroundColor": NAVY,
                    "color": CARD_TEXT,
                    "border": "none",
                    "borderRadius": "2px",
                    "padding": "10px 20px",
                    "fontFamily": FONT_SANS,
                    "fontSize": "14px",
                    "fontWeight": "600",
                    "cursor": "pointer",
                },
            ),
            dcc.Download(id="download-workbook"),
        ], style={"marginTop": "12px", "marginBottom": "8px"}),
    ], style={"marginBottom": "40px"})


# ---------------------------------------------------------------------------
# Move 1 — Net Revenue Ranking
# ---------------------------------------------------------------------------

def _compression_lead(df: pd.DataFrame) -> str:
    """Narrative lead for Move 1, with figures derived from the rendered data.

    Compares the top three retailers by gross revenue: how far apart they sit
    on gross versus on net, and the resulting compression from trade costs.
    Falls back to a figure-free sentence when fewer than three retailers are
    present or the spread is degenerate.
    """
    generic = (
        "Trade costs compress the gaps between retailers: structural trade "
        "rates and operational deductions narrow the distance between the top "
        "accounts. Click a retailer to see the breakdown."
    )
    if df.empty or len(df) < 3:
        return generic

    top3 = df.sort_values("gross_revenue", ascending=False).head(3)
    gross_spread = float(top3["gross_revenue"].max() - top3["gross_revenue"].min())
    net_spread = float(top3["net_revenue"].max() - top3["net_revenue"].min())
    if gross_spread <= 0:
        return generic

    compression = (gross_spread - net_spread) / gross_spread
    # Public labels, not real names, beside the dollar figures. Each label takes
    # "the"; only the sentence-opening one is capitalized.
    names = [f"the {display_label(n, capitalize=False)}" for n in top3["retailer"]]
    names[0] = names[0][0].upper() + names[0][1:]
    names_str = f"{', '.join(names[:-1])}, and {names[-1]}"

    return (
        f"Trade costs compress the gaps between retailers. {names_str} are "
        f"separated by ${gross_spread / 1e3:,.0f}K on gross revenue but "
        f"${net_spread / 1e3:,.0f}K on net, a {compression:.0%} compression "
        f"from structural trade rates and operational deductions. Click a "
        f"retailer to see the breakdown."
    )


def _section_net_revenue(df: pd.DataFrame, weeks: int | None = None) -> html.Div:
    initial_fig = bump_chart(df)

    # Window span is derived from the pipeline output (results_net_revenue_window),
    # never hardcoded — a reseed to a different span updates this automatically.
    span = f" Trailing {weeks} weeks." if weeks else ""

    return html.Div([
        html.Div([
            html.Span("01", style={
                "fontFamily": FONT_SANS,
                "fontSize": "12px",
                "fontWeight": "500",
                "color": RED,
                "letterSpacing": "0.06em",
                "marginRight": "10px",
            }),
            html.Span("Net Revenue Ranking", style={
                "fontFamily": FONT_SERIF,
                "fontSize": "22px",
                "fontWeight": "700",
                "color": INK,
            }),
        ], style={"marginBottom": "10px"}),

        html.P(
            _compression_lead(df),
            style={
                "fontFamily": FONT_SANS,
                "fontSize": "17px",
                "color": TEXT_PRIMARY,
                "lineHeight": "1.6",
                "maxWidth": "660px",
                "marginBottom": "20px",
            },
        ),

        # Pinned callout card (hidden until a retailer is clicked)
        html.Div(id="bump-callout", style={"display": "none"}),

        dcc.Graph(
            id="bump-chart",
            figure=initial_fig,
            config={"displayModeBar": False},
            style={"marginLeft": "-8px"},
        ),

        footnote(
            "Net revenue = gross revenue − structural trade spend − operational deductions. "
            "Structural rates from negotiated rate card in sku_costs. Operational deductions "
            "(damaged, spoilage, late delivery, short ship, label/pallet fines, pricing errors) "
            "from retailer_deductions; promo billbacks and slotting excluded to avoid "
            "double-counting with the structural rate." + span
        ),
    ], id="section-net-revenue", style={"marginBottom": SECTION_GAP})


# ---------------------------------------------------------------------------
# Move 2 — Trade Spend Efficiency
# ---------------------------------------------------------------------------

def _section_efficiency(df: pd.DataFrame, weeks: int | None = None) -> html.Div:
    fig = efficiency_chart(df) if not df.empty else None

    # Same trailing window as Move 1 ("as computed in Move 1"), derived from the
    # same pipeline output so both footnotes always agree with the data.
    span = f"trailing {weeks} weeks, " if weeks else ""

    chart_content: list = []
    if fig is not None:
        # The retailer labels take ~130px of the y-axis, so side by side the
        # chart needs 760px: narrower, each panel shrinks to ~50px and the
        # outside bar labels run under the second panel. assets/charts.css
        # shows the side-by-side chart when its container is 760px or wider
        # and the stacked version below that, so the chart fits its container
        # at every width and never scrolls sideways (owner rulings 2026-12-11
        # and 2026-12-12).
        chart_content.append(html.Div([
            html.Div(
                dcc.Graph(
                    id="efficiency-chart",
                    figure=fig,
                    config={"displayModeBar": False},
                    style={"minWidth": "760px"},
                ),
                className="chart-wide",
            ),
            html.Div(
                dcc.Graph(
                    id="efficiency-chart-phone",
                    figure=efficiency_chart(df, phone=True),
                    config={"displayModeBar": False},
                ),
                className="chart-phone",
            ),
        ], className="chart-swap"))
    else:
        chart_content.append(html.P(
            "No efficiency data. Run the pipeline first: python pipeline/run.py --moves 2",
            style={"fontFamily": FONT_SANS, "fontSize": "14px", "color": TEXT_SECONDARY},
        ))

    return html.Div([
        html.Div([
            html.Span("02", style={
                "fontFamily": FONT_SANS,
                "fontSize": "12px",
                "fontWeight": "500",
                "color": RED,
                "letterSpacing": "0.06em",
                "marginRight": "10px",
            }),
            html.Span("Trade Spend Efficiency", style={
                "fontFamily": FONT_SERIF,
                "fontSize": "22px",
                "fontWeight": "700",
                "color": INK,
            }),
        ], style={"marginBottom": "10px"}),

        html.P(
            "Not all trade spend is equally productive. The first panel shows "
            "each retailer's total trade spend as a share of gross revenue: "
            "structural rate-card discounts plus every operational deduction "
            "taken before a dollar reaches the bottom line. "
            "Sales of each promoted product during its promotion weeks, for every "
            "dollar the promotion cost.",
            style={
                "fontFamily": FONT_SANS,
                "fontSize": "17px",
                "color": TEXT_PRIMARY,
                "lineHeight": "1.6",
                "maxWidth": "660px",
                "marginBottom": "20px",
            },
        ),

        *chart_content,

        footnote(
            "Total trade spend % = structural rate-card spend plus operational "
            "deductions (damaged, spoilage, late delivery, fines), " + span +
            "as computed in Move 1. Counts scan sales of the promoted product only, "
            "at that retailer's stores, in the weeks the promotion ran. This is total "
            "sales in those weeks, not the extra sales the promotion caused. "
            "Overlapping promo weeks are counted once. Does not adjust for baseline. "
            "See Move 4 for incremental lift."
        ),
    ], id="section-efficiency", style={"marginBottom": SECTION_GAP})


# ---------------------------------------------------------------------------
# Move 3 — Leakage Detection
# ---------------------------------------------------------------------------

def _section_leakage(df_summary: pd.DataFrame) -> html.Div:
    ledger = leakage_ledger(df_summary)

    return html.Div([
        html.Div([
            html.Span("03", style={
                "fontFamily": FONT_SANS,
                "fontSize": "12px",
                "fontWeight": "500",
                "color": RED,
                "letterSpacing": "0.06em",
                "marginRight": "10px",
            }),
            html.Span("Leakage Detection", style={
                "fontFamily": FONT_SERIF,
                "fontSize": "22px",
                "fontWeight": "700",
                "color": INK,
            }),
        ], style={"marginBottom": "10px"}),

        html.P(
            "Not all trade spend is intentional. This ledger surfaces "
            "four types of leakage: promotions funded twice, billbacks "
            "with no matching promotion on record, deductions that exceed "
            "agreed rates, and charges outside the known operational set. "
            "Click a row to see the individual incidents.",
            style={
                "fontFamily": FONT_SANS,
                "fontSize": "17px",
                "color": TEXT_PRIMARY,
                "lineHeight": "1.6",
                "maxWidth": "660px",
                "marginBottom": "20px",
            },
        ),

        # Leakage summary ledger (4 rows + total)
        html.Div(id="leakage-ledger-container", children=ledger),

        # Instance drill-down — hidden until a row is clicked
        html.Div(id="leakage-instances-container", style={"marginTop": "20px"}),

        footnote(
            "Double-funded: promo_billback deductions matched to an off-invoice promotion "
            "whose SKU is on the deduction's order (discount already embedded in invoice "
            "price). Ghost: promo_billback with no matching promotion record within ±14 "
            "days. Rate discrepancy: billback exceeds the agreed promo_cost of a promotion "
            "whose SKU is on the deduction's order by >5%; a billback that is also "
            "double-funded is counted once, as double-funded. Billbacks that match a "
            "promotion by retailer and date but carry none of its SKUs are not classified. "
            "Unauthorized: deduction types outside the known operational set."
        ),
    ], id="section-leakage", style={"marginBottom": SECTION_GAP})


# ---------------------------------------------------------------------------
# Move 4 — Promotional ROI
# ---------------------------------------------------------------------------

def _section_promo_roi(df: pd.DataFrame) -> html.Div:
    fig = promo_roi_chart(df) if not df.empty else None

    chart_content: list = []
    if fig is not None:
        chart_content.extend([
            # Pinned callout card (hidden until a point is clicked)
            html.Div(id="promo-roi-callout", style={"display": "none"}),
            dcc.Graph(
                id="promo-roi-chart",
                figure=fig,
                config={"displayModeBar": False},
            ),
        ])
    else:
        chart_content.append(html.P(
            "No promo ROI data. Run the pipeline first: python pipeline/run.py --moves 4",
            style={"fontFamily": FONT_SANS, "fontSize": "14px", "color": TEXT_SECONDARY},
        ))

    measurable = int(df["has_sufficient_baseline"].sum()) if not df.empty else 0
    total = len(df) if not df.empty else 0

    return html.Div([
        html.Div([
            html.Span("04", style={
                "fontFamily": FONT_SANS,
                "fontSize": "12px",
                "fontWeight": "500",
                "color": RED,
                "letterSpacing": "0.06em",
                "marginRight": "10px",
            }),
            html.Span("Promotional ROI", style={
                "fontFamily": FONT_SERIF,
                "fontSize": "22px",
                "fontWeight": "700",
                "color": INK,
            }),
        ], style={"marginBottom": "10px"}),

        html.P(
            "Promotions above the break-even line returned more in scan revenue "
            "than they cost. Promotions below the line lost money, candidates "
            "for reallocation into higher-performing events. Click a point to see "
            "the detail.",
            style={
                "fontFamily": FONT_SANS,
                "fontSize": "17px",
                "color": TEXT_PRIMARY,
                "lineHeight": "1.6",
                "maxWidth": "660px",
                "marginBottom": "20px",
            },
        ),

        *chart_content,

        footnote(
            f"Baseline estimated from 8-week rolling median of weekly scan revenue "
            f"for the promoted SKU × retailer. {measurable} of {total} promotions "
            f"have sufficient pre-promotion data. Incremental revenue = promo-period "
            f"scan revenue minus expected baseline. The break-even line (promo cost = "
            f"incremental revenue) treats incremental revenue as fully marginal: it "
            f"omits COGS, which the Cinderhaven schema does not carry, so a promotion "
            f"only breaks even here at 100% gross margin. Applying a real SKU gross "
            f"margin would raise every break-even threshold. Gray points lack "
            f"sufficient baseline data."
        ),
    ], id="section-promo-roi", style={"marginBottom": SECTION_GAP})


# ---------------------------------------------------------------------------
# Move 5 — Accrual Reconciliation
# ---------------------------------------------------------------------------

def _section_accrual(df: pd.DataFrame) -> html.Div:
    fig = accrual_chart(df) if not df.empty else None

    # Month span is the number of monthly rows the pipeline actually produced
    # (results_accrual), not a hardcoded "12" — a shorter reseed shows fewer.
    months = len(df) if not df.empty else None
    accrued_window = f"trailing-{months}-month " if months else "trailing "

    chart_content: list = []
    if fig is not None:
        chart_content.append(dcc.Graph(
            id="accrual-chart",
            figure=fig,
            config={"displayModeBar": False},
        ))
    else:
        chart_content.append(html.P(
            "No accrual data. Run the pipeline first: python pipeline/run.py --moves 5",
            style={"fontFamily": FONT_SANS, "fontSize": "14px", "color": TEXT_SECONDARY},
        ))

    return html.Div([
        html.Div([
            html.Span("05", style={
                "fontFamily": FONT_SANS,
                "fontSize": "12px",
                "fontWeight": "500",
                "color": RED,
                "letterSpacing": "0.06em",
                "marginRight": "10px",
            }),
            html.Span("Accrual Reconciliation", style={
                "fontFamily": FONT_SERIF,
                "fontSize": "22px",
                "fontWeight": "700",
                "color": INK,
            }),
        ], style={"marginBottom": "10px"}),

        html.P(
            "Each month, the rate card implies a specific trade spend accrual. "
            "This chart compares that expected amount against the trade deductions "
            "retailers actually took. A persistent gap, in either direction, signals "
            "a mismatch between contracted terms and execution.",
            style={
                "fontFamily": FONT_SANS,
                "fontSize": "17px",
                "color": TEXT_PRIMARY,
                "lineHeight": "1.6",
                "maxWidth": "660px",
                "marginBottom": "20px",
            },
        ),

        *chart_content,

        footnote(
            "Accrued trade spend: " + accrued_window + "scan revenue × structural "
            "rate card per channel (sku_costs). Actual: trade deductions (promo "
            "billbacks, slotting) recorded in retailer_deductions, grouped by month. "
            "Operational charges (label fines, spoilage, damaged goods, delivery "
            "penalties, pricing errors) are not trade spend and are excluded. "
            "Off-invoice allowances are taken in the invoice price rather than as "
            "deductions, so they sit in accrued with no counterpart in actual. "
            "Positive variance = accrued more than was taken. Dashed line shows "
            "monthly variance on secondary axis."
        ),
    ], id="section-accrual", style={"marginBottom": SECTION_GAP})


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def create_layout() -> html.Div:
    """Return the full page layout. Loads results.db at startup."""
    _EMPTY_NET = pd.DataFrame(columns=[
        "retailer", "gross_revenue", "trade_spend", "net_revenue", "net_to_gross_ratio",
    ])
    _EMPTY_EFFICIENCY = pd.DataFrame(columns=[
        "retailer", "trade_spend_pct", "trade_spend", "gross_revenue",
        "total_promo_cost", "promo_period_revenue", "revenue_per_promo_dollar",
        "lift_measurable",
    ])
    _EMPTY_LEAKAGE = pd.DataFrame(columns=[
        "leakage_type", "display_name", "dollar_total", "instance_count", "classification",
    ])
    _EMPTY_PROMO_ROI = pd.DataFrame(columns=[
        "promo_id", "sku_id", "retailer_id", "retailer",
        "start_week", "end_week", "promo_cost", "promo_type",
        "has_sufficient_baseline", "baseline_weekly_revenue",
        "promo_revenue", "promo_weeks", "incremental_revenue",
        "incremental_margin", "is_money_losing",
    ])
    _EMPTY_ACCRUAL = pd.DataFrame(columns=["month", "accrued", "actual", "variance"])

    try:
        df_net = get_net_revenue()
        window_weeks = get_net_revenue_window_weeks()
    except FileNotFoundError:
        df_net = _EMPTY_NET
        window_weeks = None

    df_efficiency = get_trade_efficiency()
    if df_efficiency.empty:
        df_efficiency = _EMPTY_EFFICIENCY

    df_leakage = get_leakage_summary()
    if df_leakage.empty:
        df_leakage = _EMPTY_LEAKAGE

    df_promo_roi = get_promo_roi()
    if df_promo_roi.empty:
        df_promo_roi = _EMPTY_PROMO_ROI

    df_accrual = get_accrual()
    if df_accrual.empty:
        df_accrual = _EMPTY_ACCRUAL

    return html.Div([
        dcc.Store(id="bump-pin-store", data=None),
        dcc.Store(id="leakage-pin-store", data=None),
        dcc.Store(id="promo-roi-pin-store", data=None),
        html.Div([
            _brand_header(),
            _section_net_revenue(df_net, window_weeks),
            _section_efficiency(df_efficiency, window_weeks),
            _section_leakage(df_leakage),
            _section_promo_roi(df_promo_roi),
            _section_accrual(df_accrual),
            html.P([
                "Built by ",
                html.A("Lailara LLC", href="https://lailarallc.com",
                       target="_blank", rel="noopener",
                       style={"color": TEXT_SECONDARY}),
                ": data hygiene and process hygiene.",
            ], style={
                "fontFamily": FONT_SANS,
                "fontSize": "12px",
                "color": TEXT_SECONDARY,
                "marginTop": "48px",
            }),
        ], style={
            "maxWidth": CONTENT_MAX_WIDTH,
            "margin": "0 auto",
            "padding": "48px 24px",
            "fontFamily": FONT_SANS,
        }),
    ], style={"background": CANVAS, "minHeight": "100vh"})
