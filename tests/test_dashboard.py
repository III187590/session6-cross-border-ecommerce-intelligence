"""Smoke and interaction tests for the Streamlit dashboard."""
from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_renders_without_exception() -> None:
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception
    assert len(at.tabs) == 6
    assert any("kpi-grid" in m.value for m in at.markdown)
    assert len(at.dataframe) >= 5


def test_dashboard_interactions_do_not_error() -> None:
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    # Change category in the pricing selector
    pricing_selector = at.selectbox[1]
    pricing_selector.select("Home Decor").run()
    assert not at.exception
    # Add a destination in logistics tab
    logistics_multi = at.multiselect[1]
    logistics_multi.set_value(["DEU", "FRA", "CAN"]).run()
    assert not at.exception
    # Filter markets by region and ePacket-only
    at.multiselect[0].set_value(["Europe & Central Asia"]).run()
    at.checkbox[0].check().run()
    assert not at.exception
    assert any("kpi-grid" in m.value for m in at.markdown)