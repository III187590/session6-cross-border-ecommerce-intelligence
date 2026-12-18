"""Integrate World Bank, ePacket, Online Retail II and catalogue data.

Builds the cross-country market opportunity score and the final priority ranking.

Run from the project root:
    python src/analyze.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

INDICATORS = {
    "SP.POP.TOTL": "population_total",
    "NY.GDP.PCAP.CD": "gdp_per_capita_usd",
    "IT.NET.USER.ZS": "internet_users_pct",
    "IT.CEL.SETS.P2": "mobile_subs_per_100",
    "SP.URB.TOTL.IN.ZS": "urban_population_pct",
    "LP.LPI.OVRL.XQ": "logistics_lpi_score",
    "PA.NUS.FCRF": "official_exchange_rate_lcu_per_usd",
    "PA.NUS.PPP": "ppp_conversion_factor",
    "FP.CPI.TOTL.ZG": "inflation_pct",
    "NE.EXP.GNFS.ZS": "exports_pct_gdp",
}

PILLAR_WEIGHTS = {
    "market_size_score": 0.18,
    "purchasing_power_score": 0.25,
    "digital_readiness_score": 0.20,
    "logistics_score": 0.27,
    "trade_openness_score": 0.10,
}

PRIORITY_WEIGHTS = {"opportunity": 0.60, "retail_signal": 0.25, "shipping_cost": 0.15}


def pct_rank(series: pd.Series) -> pd.Series:
    return series.rank(pct=True, method="average") * 100


def build_country_macro() -> pd.DataFrame:
    meta_payload = json.loads((RAW / "world_bank_countries.json").read_text(encoding="utf-8"))[1]
    meta = pd.DataFrame([
        {
            "iso3": c["id"],
            "iso2": c["iso2Code"],
            "country": c["name"].strip(),
            "region": c["region"]["value"].strip(),
            "income_level": c["incomeLevel"]["value"].strip(),
            "capital": c["capitalCity"],
            "latitude": c.get("latitude"),
            "longitude": c.get("longitude"),
        }
        for c in meta_payload
        if c["region"]["value"].strip() != "Aggregates"
    ])

    panel = meta.set_index("iso3").copy()
    year_cols = []
    for code, col in INDICATORS.items():
        payload = json.loads((RAW / f"world_bank_{code}.json").read_text(encoding="utf-8"))[1]
        obs = pd.DataFrame([
            {"iso3": r["countryiso3code"], "year": int(r["date"]), "value": r["value"]}
            for r in payload if r["value"] is not None
        ])
        obs = obs[obs["iso3"].isin(panel.index)]
        latest = obs.sort_values("year").drop_duplicates("iso3", keep="last").set_index("iso3")
        panel[col] = latest["value"]
        panel[f"{col}_year"] = latest["year"]
        year_cols.append(f"{col}_year")

    panel = panel.reset_index()
    panel["gdp_total_usd"] = panel["gdp_per_capita_usd"] * panel["population_total"]
    panel["log_population"] = np.log10(panel["population_total"])
    panel["log_gdp_per_capita"] = np.log10(panel["gdp_per_capita_usd"])
    return panel


def score_markets(panel: pd.DataFrame) -> pd.DataFrame:
    scored = panel.copy()
    core = [
        "population_total", "gdp_per_capita_usd", "internet_users_pct",
        "mobile_subs_per_100", "logistics_lpi_score", "exports_pct_gdp",
    ]
    scored["is_complete_for_score"] = scored[core].notna().all(axis=1)

    eligible = scored[scored["is_complete_for_score"]].copy()
    eligible["market_size_score"] = pct_rank(eligible["gdp_total_usd"]).round(1)
    eligible["purchasing_power_score"] = pct_rank(eligible["gdp_per_capita_usd"]).round(1)
    eligible["internet_score"] = pct_rank(eligible["internet_users_pct"])
    eligible["mobile_score"] = pct_rank(eligible["mobile_subs_per_100"])
    eligible["digital_readiness_score"] = (
        0.6 * eligible["internet_score"] + 0.4 * eligible["mobile_score"]
    ).round(1)
    eligible["logistics_score"] = pct_rank(eligible["logistics_lpi_score"]).round(1)
    eligible["trade_openness_score"] = pct_rank(eligible["exports_pct_gdp"]).round(1)
    eligible["market_opportunity_score"] = sum(
        eligible[col] * weight for col, weight in PILLAR_WEIGHTS.items()
    ).round(1)
    eligible["opportunity_rank"] = eligible["market_opportunity_score"].rank(
        ascending=False, method="min"
    ).astype("Int64")

    out = scored.merge(
        eligible[[
            "iso3", "market_size_score", "purchasing_power_score", "digital_readiness_score",
            "logistics_score", "trade_openness_score", "market_opportunity_score",
            "opportunity_rank", "internet_score", "mobile_score",
        ]],
        on="iso3", how="left",
    )
    return out.sort_values("market_opportunity_score", ascending=False, na_position="last")


def build_priority_ranking(markets: pd.DataFrame) -> pd.DataFrame:
    retail = pd.read_csv(PROCESSED / "retail_country_summary.csv")
    shipments = pd.read_csv(PROCESSED / "epacket_country_summary.csv")
    retail_cols = retail[[
        "iso3", "Country", "revenue_gbp", "orders", "customers", "avg_order_value_gbp",
        "top_category", "yoy_growth_pct", "like_for_like_price_index_vs_uk",
        "export_revenue_share_pct",
    ]].rename(columns={
        "Country": "retail_country_name", "revenue_gbp": "retail_revenue_gbp",
        "orders": "retail_orders", "customers": "retail_known_customers",
        "avg_order_value_gbp": "retail_avg_order_value_gbp",
    })

    df = shipments.merge(markets, on="iso3", how="left").merge(retail_cols, on="iso3", how="left")
    # Gibraltar has no World Bank macro record, so keep it in the shipping analysis
    # but exclude it from the integrated priority ranking (40 scoreable destinations).
    df = df[df["market_opportunity_score"].notna()].reset_index(drop=True)
    df["retail_revenue_gbp"] = df["retail_revenue_gbp"].fillna(0.0)
    df["has_retail_sales"] = df["retail_revenue_gbp"] > 0
    df["retail_demand_score"] = pct_rank(df["retail_revenue_gbp"]).round(1)
    df["shipping_cost_score"] = pct_rank(-df["rate_8oz_usd"]).round(1)
    df["priority_score"] = (
        PRIORITY_WEIGHTS["opportunity"] * df["market_opportunity_score"]
        + PRIORITY_WEIGHTS["retail_signal"] * df["retail_demand_score"]
        + PRIORITY_WEIGHTS["shipping_cost"] * df["shipping_cost_score"]
    ).round(1)
    df = df.sort_values("priority_score", ascending=False).reset_index(drop=True)
    df["priority_rank"] = np.arange(1, len(df) + 1)
    df["tier"] = np.where(df["priority_rank"] <= 5, "Tier 1",
                 np.where(df["priority_rank"] <= 12, "Tier 2", "Tier 3"))
    return df


def main() -> None:
    print("Building country macro panel ...")
    macro = build_country_macro()
    macro.to_csv(PROCESSED / "country_macro_panel.csv", index=False, encoding="utf-8")
    print(f"    {len(macro)} economies, {int(macro['logistics_lpi_score'].notna().sum())} with LPI")

    print("Scoring market opportunity ...")
    markets = score_markets(macro)
    markets.to_csv(PROCESSED / "market_opportunity_scores.csv", index=False, encoding="utf-8")
    scored = markets["market_opportunity_score"].notna().sum()
    print(f"    scored {int(scored)} complete-case economies")

    print("Building ePacket priority market ranking ...")
    priority = build_priority_ranking(markets)
    priority.to_csv(PROCESSED / "market_priority_ranking.csv", index=False, encoding="utf-8")

    top10 = priority.head(12)[[
        "priority_rank", "country", "iso3", "zone", "market_opportunity_score",
        "retail_revenue_gbp", "retail_demand_score", "rate_8oz_usd", "priority_score", "tier",
    ]]
    print(top10.to_string(index=False))

    summary = {
        "n_economies": int(len(macro)),
        "n_scored": int(scored),
        "pillar_weights": PILLAR_WEIGHTS,
        "priority_weights": PRIORITY_WEIGHTS,
        "top_10_priority_markets": priority.head(10)[[
            "priority_rank", "country", "iso3", "priority_score", "market_opportunity_score",
            "retail_revenue_gbp", "rate_8oz_usd", "tier",
        ]].to_dict(orient="records"),
        "top_10_opportunity_markets": markets.dropna(subset=["market_opportunity_score"]).head(10)[[
            "country", "iso3", "market_opportunity_score", "gdp_per_capita_usd",
            "internet_users_pct", "logistics_lpi_score",
        ]].to_dict(orient="records"),
    }
    (PROCESSED / "market_summary.json").write_text(json.dumps(summary, indent=2, default=float), encoding="utf-8")
    print("Done.")


if __name__ == "__main__":
    main()