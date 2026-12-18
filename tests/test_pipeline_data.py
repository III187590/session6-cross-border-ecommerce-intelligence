"""Validation tests for the processed tables and the Streamlit dashboard."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


@pytest.fixture(scope="session")
def quality() -> dict:
    return json.loads((PROCESSED / "data_quality.json").read_text(encoding="utf-8"))


def test_all_processed_outputs_exist() -> None:
    expected = [
        "retail_monthly.csv", "retail_monthly_seasonality.csv", "retail_weekday_hour.csv",
        "retail_category_summary.csv", "retail_category_month.csv", "retail_country_summary.csv",
        "retail_top_products.csv", "retail_price_by_category_market.csv",
        "catalog_products.csv", "catalog_category_summary.csv", "catalog_shipping_burden.csv",
        "epacket_rates_tidy.csv", "epacket_country_summary.csv", "epacket_weight_curve.csv",
        "country_macro_panel.csv", "market_opportunity_scores.csv", "market_priority_ranking.csv",
        "data_quality.json", "epacket_analysis.json", "market_summary.json",
    ]
    missing = [name for name in expected if not (PROCESSED / name).exists()]
    assert missing == []


def test_cleaning_accounts_for_every_raw_row(quality: dict) -> None:
    rq = quality["retail_cleaning"]
    assert rq["raw_rows"] == 1_067_371
    assert rq["total_rows_accounted"] == rq["raw_rows"]
    assert rq["analysis_rows"] == 978_793
    assert rq["analysis_rows"] < rq["raw_rows"]
    assert rq["extreme_outlier_rows_excluded"] >= 1
    assert rq["duplicate_rows_removed"] > 0
    assert rq["analysis_revenue_gbp"] > 18_000_000


def test_monthly_and_country_revenue_reconcile(quality: dict) -> None:
    target = quality["retail_cleaning"]["analysis_revenue_gbp"]
    monthly = pd.read_csv(PROCESSED / "retail_monthly.csv")
    countries = pd.read_csv(PROCESSED / "retail_country_summary.csv")
    assert monthly["ym"].nunique() == 24
    assert not monthly["ym"].str.contains("2011-12").any()
    assert monthly["revenue_gbp"].sum() == pytest.approx(target, rel=1e-6)
    assert countries["revenue_gbp"].sum() == pytest.approx(target, rel=1e-6)
    assert monthly["revenue_gbp"].gt(0).all()
    assert (monthly["avg_order_value_gbp"] > 0).all()


def test_category_summary_shares_and_growth() -> None:
    cat = pd.read_csv(PROCESSED / "retail_category_summary.csv")
    assert cat["category"].nunique() == 10
    assert cat["revenue_share_pct"].sum() == pytest.approx(100, abs=0.1)
    assert cat["category"].is_unique
    assert cat["revenue_gbp"].gt(0).all()
    kitchen = cat.set_index("category").loc["Kitchen & Dining"]
    assert kitchen["revenue_share_pct"] == pytest.approx(25.35, abs=0.1)
    assert kitchen["yoy_growth_pct"] == pytest.approx(14.3, abs=0.1)


def test_seasonality_index_peaks_in_november() -> None:
    season = pd.read_csv(PROCESSED / "retail_monthly_seasonality.csv")
    assert len(season) == 12
    assert season["month"].tolist() == list(range(1, 13))
    peak = season.sort_values("seasonal_index", ascending=False).iloc[0]
    trough = season.sort_values("seasonal_index").iloc[0]
    assert peak["month_name"] == "Nov"
    assert trough["month_name"] == "Feb"
    assert peak["seasonal_index"] / trough["seasonal_index"] > 2.5


def test_epacket_rates_cover_all_destinations_and_weights() -> None:
    tidy = pd.read_csv(PROCESSED / "epacket_rates_tidy.csv")
    summary = pd.read_csv(PROCESSED / "epacket_country_summary.csv")
    analysis = json.loads((PROCESSED / "epacket_analysis.json").read_text(encoding="utf-8"))
    assert summary["iso3"].nunique() == 41
    assert tidy["weight_oz"].nunique() == 71
    assert len(tidy) == 41 * 71
    assert tidy["rate_usd"].gt(0).all()
    assert summary["slope_usd_per_lb"].gt(0).all()
    assert analysis["pooled_linear_fit"]["slope_usd_per_lb"] == pytest.approx(8.01, abs=0.05)
    assert analysis["median_rate_8oz_usd"] == pytest.approx(9.34, abs=0.01)


def test_catalog_and_shipping_burden() -> None:
    catalog = pd.read_csv(PROCESSED / "catalog_products.csv")
    burden = pd.read_csv(PROCESSED / "catalog_shipping_burden.csv")
    assert len(catalog) == 194
    assert catalog["category"].nunique() == 24
    assert len(burden) == 24
    assert burden["ship_share_8oz_pct"].gt(0).all()
    assert catalog["price_usd"].gt(0).all()


def test_market_scores_and_priority_ranking() -> None:
    markets = pd.read_csv(PROCESSED / "market_opportunity_scores.csv")
    priority = pd.read_csv(PROCESSED / "market_priority_ranking.csv")
    scored = markets.dropna(subset=["market_opportunity_score"])
    assert len(scored) == 150
    assert scored["market_opportunity_score"].between(0, 100).all()
    assert len(priority) == 40
    assert priority["priority_score"].notna().all()
    assert priority["priority_score"].is_monotonic_decreasing
    assert priority["tier"].value_counts().to_dict() == {"Tier 3": 28, "Tier 2": 7, "Tier 1": 5}
    assert priority.iloc[0]["iso3"] == "SGP"
    assert set(priority.head(5)["iso3"]) == {"SGP", "HKG", "SWE", "DEU", "NLD"}


def test_price_variation_across_markets() -> None:
    pcm = pd.read_csv(PROCESSED / "retail_price_by_category_market.csv")
    assert pcm["price_index_vs_uk"].notna().all()
    assert (pcm["line_items"] >= 40).all()
    kitchen = pcm[pcm["category"] == "Kitchen & Dining"]
    assert kitchen["price_index_vs_uk"].max() > 100
    assert kitchen["price_index_vs_uk"].min() < 70