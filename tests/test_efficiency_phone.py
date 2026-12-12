"""The phone version of the efficiency chart fits a phone column and keeps every value.

Design system (owner ruling, 2026-12-11): at 640px and below a chart never
scrolls sideways; it is redrawn to fit and keeps every data point.
"""
import pandas as pd

from app.charts import efficiency_chart

DF = pd.DataFrame({
    "retailer": ["A", "B", "C"],
    "trade_spend_pct": [0.088, 0.109, 0.128],
    "revenue_per_promo_dollar": [4.4, None, 6.8],
    "lift_measurable": [1, 0, 1],
})


def test_phone_chart_stacks_panels():
    fig = efficiency_chart(DF, phone=True)
    # Two panels, one above the other: both bar traces use the same x span.
    assert fig.layout.xaxis.domain == fig.layout.xaxis2.domain
    assert fig.layout.yaxis.domain != fig.layout.yaxis2.domain
    assert fig.layout.width is None  # sized by the phone column, not fixed


def test_phone_chart_keeps_every_value():
    wide, phone = efficiency_chart(DF), efficiency_chart(DF, phone=True)
    for w, p in zip(wide.data, phone.data):
        assert list(w.x) == list(p.x)
        assert list(w.y) == list(p.y)
        assert list(w.text) == list(p.text)
        assert list(w.marker.color) == list(p.marker.color)


def test_phone_chart_wrapper_has_no_min_width():
    from app.layout import _section_efficiency

    section = _section_efficiency(DF)
    swap = [c for c in section.children if getattr(c, "className", None) == "chart-swap"]
    assert len(swap) == 1
    wide = [c for c in swap[0].children if c.className == "chart-wide"]
    # No sideways-scroll box at any width (owner ruling, 2026-12-12).
    assert "overflowX" not in (getattr(wide[0], "style", None) or {})
    phone = [c for c in swap[0].children if c.className == "chart-phone"]
    assert len(phone) == 1
    style = getattr(phone[0], "style", None) or {}
    assert "minWidth" not in style and "overflowX" not in style
    assert "minWidth" not in (getattr(phone[0].children, "style", None) or {})
