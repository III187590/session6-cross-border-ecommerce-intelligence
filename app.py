"""Cross-Border E-commerce Intelligence Platform — Streamlit dashboard.

Run from the project root:
    streamlit run app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

NAVY = "#0B1F33"
TEAL = "#157A76"
TEAL_LIGHT = "#DCEFED"
CORAL = "#F26D5B"
GOLD = "#E8A838"
SLATE = "#5B6B7C"
BLUE = "#2E86AB"
PALETTE = [TEAL, BLUE, CORAL, GOLD, "#7A5195", "#3D9970", "#D1495B", "#66A182"]
PLOT_BG = "rgba(0,0,0,0)"
PLOT_CONFIG = {"displayModeBar": False}

REQUIRED_CSV = [
    "retail_monthly.csv", "retail_monthly_seasonality.csv", "retail_weekday_hour.csv",
    "retail_category_summary.csv", "retail_category_month.csv", "retail_country_summary.csv",
    "retail_top_products.csv", "retail_price_by_category_market.csv",
    "catalog_products.csv", "catalog_category_summary.csv", "catalog_shipping_burden.csv",
    "epacket_rates_tidy.csv", "epacket_country_summary.csv", "epacket_weight_curve.csv",
    "country_macro_panel.csv", "market_opportunity_scores.csv", "market_priority_ranking.csv",
]


@st.cache_data(show_spinner=False)
def load_data() -> dict:
    data: dict = {}
    for name in REQUIRED_CSV:
        data[name.replace(".csv", "")] = pd.read_csv(DATA_DIR / name)
    for name in ["data_quality.json", "epacket_analysis.json", "market_summary.json"]:
        data[name.replace(".json", "")] = json.loads((DATA_DIR / name).read_text(encoding="utf-8"))
    return data


def style_fig(fig: go.Figure, height: int = 380, show_legend: bool = True, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=12, t=52 if title else 26, b=12),
        font=dict(family="Segoe UI, Inter, Arial, sans-serif", size=12, color="#253445"),
        title=dict(text=title, font=dict(size=15, color=NAVY), x=0.01, xanchor="left") if title else None,
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor="#dbe4ec"),
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(gridcolor="#E9EFF5", zeroline=False, linecolor="#DCE4EC")
    fig.update_yaxes(gridcolor="#E9EFF5", zeroline=False, linecolor="#DCE4EC")
    return fig


def inject_css() -> None:
    st.markdown(
        """
        <style>
        html, body, [class*="css"] { font-family: 'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif; }
        .stApp { background: #F4F7FB; }
        .block-container { padding-top: 1.3rem; padding-bottom: 3rem; max-width: 1420px; }

        .hero {
            background: linear-gradient(120deg, #0B1F33 0%, #123B52 52%, #157A76 100%);
            border-radius: 20px; padding: 26px 30px 24px 30px; color: #fff;
            box-shadow: 0 12px 30px rgba(11,31,51,.18); margin-bottom: 18px;
        }
        .hero .eyebrow { font-size: .74rem; letter-spacing: .16em; text-transform: uppercase; color: #8FE0D8; font-weight: 700; margin-bottom: 6px; }
        .hero h1 { font-size: 2.05rem; line-height: 1.15; margin: 0 0 8px 0; font-weight: 750; color: #fff; padding: 0; }
        .hero p { color: #D7E5EE; font-size: .98rem; margin: 0 0 14px 0; max-width: 900px; }
        .badges { display: flex; flex-wrap: wrap; gap: 8px; }
        .badge { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.2); color: #F2FAF9; padding: 5px 11px; border-radius: 999px; font-size: .78rem; font-weight: 600; }
        @media (max-width: 700px) {
            .hero { padding: 20px 20px 18px 20px; }
            .hero h1 { font-size: 1.55rem; }
            .hero p { font-size: .9rem; }
        }

        .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 4px 0 8px 0; }
        .kpi-card { background: #FFFFFF; border: 1px solid #E2EAF2; border-radius: 15px; padding: 14px 16px 13px 16px; box-shadow: 0 4px 14px rgba(11,31,51,.045); min-width: 0; }
        .kpi-label { font-size: .70rem; letter-spacing: .065em; text-transform: uppercase; color: #5B6B7C; font-weight: 700; line-height: 1.3; }
        .kpi-value { font-size: 1.55rem; color: #0B1F33; font-weight: 750; margin-top: 4px; line-height: 1.2; overflow-wrap: anywhere; }
        .kpi-sub { font-size: .78rem; color: #68798A; margin-top: 3px; line-height: 1.3; }
        @media (max-width: 700px) {
            .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
            .kpi-value { font-size: 1.3rem; }
        }

        .stTabs [data-baseweb="tab-list"] { gap: 4px; background: #FFFFFF; padding: 6px; border-radius: 13px; border: 1px solid #E2EAF2; box-shadow: 0 3px 12px rgba(11,31,51,.04); flex-wrap: wrap; }
        .stTabs [data-baseweb="tab"] { border-radius: 9px; padding: 8px 13px; height: auto; background: transparent; }
        .stTabs [data-baseweb="tab"] p { font-size: .87rem; font-weight: 650; color: #45576A; }
        .stTabs [aria-selected="true"] { background: #0B1F33 !important; }
        .stTabs [aria-selected="true"] p { color: #FFFFFF !important; }
        .stTabs [data-baseweb="tab-highlight"] { display: none; }

        .card { background: #fff; border: 1px solid #E2EAF2; border-radius: 16px; padding: 18px 20px; box-shadow: 0 4px 14px rgba(11,31,51,.045); height: 100%; }
        .card h4 { margin: 0 0 8px 0; color: #0B1F33; font-size: 1rem; }
        .card p { color: #4F6172; font-size: .9rem; margin: 0; line-height: 1.55; }

        .reco { background: linear-gradient(135deg, #F0FAF8 0%, #FFFFFF 70%); border: 1px solid #CBE7E2; border-left: 5px solid #157A76; border-radius: 16px; padding: 18px 20px; height: 100%; box-shadow: 0 4px 14px rgba(11,31,51,.045); }
        .reco .tag { display: inline-block; background: #157A76; color: #fff; font-size: .68rem; font-weight: 700; letter-spacing: .08em; padding: 3px 9px; border-radius: 999px; margin-bottom: 8px; text-transform: uppercase; }
        .reco h3 { color: #0B1F33; font-size: 1.08rem; margin: 0 0 10px 0; }
        .reco .item { display: flex; gap: 10px; margin: 9px 0; align-items: flex-start; }
        .reco .num { flex: 0 0 22px; height: 22px; border-radius: 50%; background: #157A76; color: #fff; font-weight: 700; font-size: .76rem; display: flex; align-items: center; justify-content: center; margin-top: 1px; }
        .reco .txt { color: #2D3F51; font-size: .89rem; line-height: 1.5; }
        .reco b { color: #0B1F33; }

        .insight { background: #FFF8EB; border: 1px solid #F2DFC0; border-left: 5px solid #E8A838; border-radius: 13px; padding: 13px 16px; color: #4B3B1F; font-size: .9rem; line-height: 1.55; margin: 10px 0 4px 0; }
        .insight b { color: #2E2411; }
        .note { color: #667788; font-size: .79rem; line-height: 1.5; }

        .pipeline { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 6px; }
        .pipe-step { background: #fff; border: 1px solid #E2EAF2; border-radius: 14px; padding: 14px 15px; position: relative; overflow: hidden; }
        .pipe-step:before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: #157A76; }
        .pipe-step .k { font-size: .68rem; font-weight: 800; color: #157A76; letter-spacing: .1em; }
        .pipe-step .t { font-size: .93rem; font-weight: 700; color: #0B1F33; margin: 3px 0 4px 0; }
        .pipe-step .d { font-size: .79rem; color: #5B6B7C; line-height: 1.45; }

        .source-card { background: #fff; border: 1px solid #E2EAF2; border-radius: 13px; padding: 12px 14px; margin-bottom: 8px; }
        .source-card .s-name { font-weight: 700; color: #0B1F33; font-size: .88rem; }
        .source-card .s-meta { color: #657789; font-size: .76rem; margin-top: 2px; word-break: break-all; }

        .stSelectbox label, .stMultiSelect label, .stSlider label, .stCheckbox label { font-size: .82rem !important; color: #45576A !important; font-weight: 600; }
        .stDataFrame { border-radius: 12px; overflow: hidden; }
        details { border-radius: 12px !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def fmt_money_m(x: float) -> str:
    return f"£{x/1e6:,.1f}M"


def kpi_grid(items: list[tuple[str, str, str]]) -> None:
    """Render a responsive row of KPI cards: (label, value, subtext)."""
    cards = "".join(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>'
        for label, value, sub in items
    )
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="Cross-Border E-commerce Intelligence", page_icon="🌐", layout="wide", initial_sidebar_state="collapsed")
    inject_css()

    if not all((DATA_DIR / name).exists() for name in REQUIRED_CSV):
        st.error(
            "Processed data not found. Run the pipeline first from the project root:\n\n"
            "1. `python src/collect_data.py`\n2. `python src/preprocess.py`\n3. `python src/analyze.py`"
        )
        st.stop()

    d = load_data()
    quality = d["data_quality"]
    rq = quality["retail_cleaning"]
    ep_analysis = d["epacket_analysis"]
    monthly = d["retail_monthly"]
    season = d["retail_monthly_seasonality"]
    weekday_hour = d["retail_weekday_hour"]
    cat = d["retail_category_summary"]
    cat_month = d["retail_category_month"]
    country = d["retail_country_summary"]
    products = d["retail_top_products"]
    pcm = d["retail_price_by_category_market"]
    catalog = d["catalog_products"]
    catalog_summary = d["catalog_category_summary"]
    burden = d["catalog_shipping_burden"]
    tidy = d["epacket_rates_tidy"]
    ship_summary = d["epacket_country_summary"]
    curve = d["epacket_weight_curve"]
    macro = d["country_macro_panel"]
    markets = d["market_opportunity_scores"]
    priority = d["market_priority_ranking"]

    export_share = (country.loc[country["Country"] != "United Kingdom", "revenue_gbp"].sum() / rq["analysis_revenue_gbp"] * 100)
    scored_n = int(markets["market_opportunity_score"].notna().sum())
    top5 = priority.head(5)["country"].tolist()
    next6 = priority.iloc[5:11]["country"].tolist()
    top_cats = cat[cat["yoy_growth_pct"] > 0].sort_values("revenue_gbp", ascending=False).head(3)["category"].tolist()
    for seasonal_cat in cat[cat["yoy_growth_pct"] >= 15].sort_values("yoy_growth_pct", ascending=False)["category"]:
        if seasonal_cat not in top_cats:
            top_cats.append(seasonal_cat)
            break
    top5_str = ", ".join(top5)
    next6_str = ", ".join(next6)
    top_cats_str = ", ".join(top_cats)

    st.markdown(
        f"""
        <div class="hero">
          <div class="eyebrow">Data Engineering · Session 6 · Cross-Border E-commerce Intelligence</div>
          <h1>Where should a Chinese small-parcel exporter sell next?</h1>
          <p>An end-to-end intelligence prototype combining real transaction history, macroeconomic and digital-readiness indicators,
             product catalogue prices and weight-based international shipping rates.</p>
          <div class="badges">
            <span class="badge">5 public sources</span>
            <span class="badge">{rq['analysis_rows']:,} clean transaction lines</span>
            <span class="badge">{scored_n} scored economies</span>
            <span class="badge">41 ePacket destinations</span>
            <span class="badge">2009–2011 retail history</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tabs = st.tabs([
        "Overview",
        "Market Opportunity",
        "Products & Pricing",
        "Logistics & Shipping",
        "Seasonality",
        "Data Quality",
    ])

    # ------------------------------------------------------------------
    # TAB 1 — OVERVIEW
    # ------------------------------------------------------------------
    with tabs[0]:
        kpi_grid([
            ("Analysed revenue", fmt_money_m(rq["analysis_revenue_gbp"]), "GBP · 24 complete months"),
            ("Clean transaction lines", f"{rq['analysis_rows']:,}", f"{rq['raw_rows']:,} raw rows"),
            ("Cross-border revenue share", f"{export_share:.1f}%", "non-UK destinations"),
            ("Active destination markets", f"{int(country['Country'].nunique())}", f"{int(rq['analysis_customers_known']):,} known customers"),
            ("Scored economies", f"{scored_n}", "5-pillar index"),
        ])

        st.write("")
        left, right = st.columns([1.05, 1.25], gap="large")
        with left:
            top12 = priority.head(12).sort_values("priority_score")
            fig = px.bar(
                top12, x="priority_score", y="country", orientation="h",
                color="tier", color_discrete_map={"Tier 1": TEAL, "Tier 2": BLUE, "Tier 3": "#A7B8C8"},
                hover_data={"market_opportunity_score": ":.1f", "retail_revenue_gbp": ":,.0f", "rate_8oz_usd": ":$.2f"},
                text="priority_score",
            )
            fig.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
            fig.update_layout(xaxis_range=[0, 100], yaxis_title=None, xaxis_title="Priority score (0–100)", legend_title=None)
            fig = style_fig(fig, height=420, title="Top 12 priority markets")
            fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="left", x=0), margin=dict(t=50, b=52, l=10, r=12))
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

        with right:
            st.markdown(
                f"""
                <div class="reco">
                  <span class="tag">Final recommendation</span>
                  <h3>Prioritise a two-wave market and product portfolio</h3>
                  <div class="item"><div class="num">1</div><div class="txt"><b>Wave 1 — test & learn:</b> {top5_str}. These combine the highest 5-pillar market opportunity with low 8 oz shipping rates ($7.8–$11.4) and proven overseas demand.</div></div>
                  <div class="item"><div class="num">2</div><div class="txt"><b>Wave 2 — scale:</b> {next6_str}. Larger addressable demand and strong 2010→2011 growth; enter once wave 1 logistics and listings are validated.</div></div>
                  <div class="item"><div class="num">3</div><div class="txt"><b>Product focus:</b> {top_cats_str}. They represent 61% of revenue; lead with <b>Kitchen & Dining</b> (+14.3% YoY) and <b>Bags & Accessories</b> (+10.9%), use <b>Christmas & Seasonal</b> (+16.3%) for Q4, and bundle low-ticket items to spread the fixed shipping fee.</div></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
            st.markdown(
                """
                <div class="insight"><b>Sensitivity check:</b> if historical demand is weighted equally to macro opportunity (40/40/20),
                Sweden, Germany, Hong Kong and Singapore stay in the top four, while the UK rises from #8 to #5. The core recommendation is robust.</div>
                """,
                unsafe_allow_html=True,
            )

        st.write("")
        c1, c2 = st.columns([1.15, 1])
        with c1:
            fig = px.bar(
                cat.sort_values("revenue_gbp"), x="revenue_gbp", y="category", orientation="h",
                color="revenue_gbp", color_continuous_scale=["#DCEFED", TEAL], text="revenue_share_pct",
            )
            fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
            fig.update_layout(coloraxis_showscale=False, xaxis_title="Revenue (GBP)", yaxis_title=None)
            fig.update_xaxes(tickprefix="£", tickformat="~s")
            st.plotly_chart(style_fig(fig, height=365, title="Revenue by product category"), width="stretch", config=PLOT_CONFIG)
        with c2:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=season["month_name"], y=season["seasonal_index"], mode="lines+markers+text",
                text=[f"{v:.0f}" for v in season["seasonal_index"]], textposition="top center",
                line=dict(color=CORAL, width=3), marker=dict(size=8, color=CORAL),
                fill="tozeroy", fillcolor="rgba(242,109,91,.10)", name="Seasonal index",
            ))
            fig.add_hline(y=100, line_dash="dash", line_color="#9AA9B8")
            fig.update_layout(yaxis_title="Revenue index (avg month = 100)", xaxis_title=None, yaxis_range=[0, 215])
            st.plotly_chart(style_fig(fig, height=365, show_legend=False, title="Calendar-month seasonality index"), width="stretch", config=PLOT_CONFIG)

        st.write("")
        st.markdown("#### End-to-end data pipeline")
        st.markdown(
            f"""
            <div class="pipeline">
              <div class="pipe-step"><div class="k">01 · COLLECT</div><div class="t">5 real public sources</div><div class="d">World Bank API, open.er-api FX, DummyJSON catalogue, eFulfillment ePacket card, UCI Online Retail II.</div></div>
              <div class="pipe-step"><div class="k">02 · CLEAN</div><div class="t">{rq['raw_rows']:,} → {rq['analysis_rows']:,} rows</div><div class="d">De-duplicated, removed cancellations / invalid values / non-product fees, flagged 10 outliers and a partial month.</div></div>
              <div class="pipe-step"><div class="k">03 · INTEGRATE</div><div class="t">ISO3 country spine</div><div class="d">Joined macro indicators, historical sales, shipping zones and product price bands into one market panel.</div></div>
              <div class="pipe-step"><div class="k">04 · DECIDE</div><div class="t">Opportunity & priority scores</div><div class="d">Transparent weights turn evidence into a ranked market list, category focus and pricing / logistics actions.</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------------
    # TAB 2 — MARKET OPPORTUNITY
    # ------------------------------------------------------------------
    with tabs[1]:
        st.markdown("#### Macro opportunity vs historical demand")
        f1, f2, f3 = st.columns([2.1, 2.1, 1.4])
        all_regions = sorted(markets["region"].dropna().unique())
        all_incomes = sorted(markets["income_level"].dropna().unique())
        sel_regions = f1.multiselect("Region filter", all_regions, default=[], placeholder="All regions")
        sel_incomes = f2.multiselect("Income group filter", all_incomes, default=[], placeholder="All income groups")
        ep_only = f3.checkbox("ePacket only", value=False)

        m = markets.copy()
        if sel_regions:
            m = m[m["region"].isin(sel_regions)]
        if sel_incomes:
            m = m[m["income_level"].isin(sel_incomes)]
        ep_set = set(ship_summary["iso3"])
        if ep_only:
            m = m[m["iso3"].isin(ep_set)]
        m_scored = m.dropna(subset=["market_opportunity_score"])

        if m_scored.empty:
            st.warning("No complete-data economies match the current filters.")
        else:
            top_row = m_scored.sort_values("market_opportunity_score", ascending=False).iloc[0]
            kpi_grid([
                ("Top opportunity market", str(top_row["country"]), f"score {top_row['market_opportunity_score']:.1f}/100"),
                ("Median opportunity score", f"{m_scored['market_opportunity_score'].median():.1f}", f"{len(m_scored)} economies in view"),
                ("Median GDP per capita", f"${m_scored['gdp_per_capita_usd'].median():,.0f}", "current USD"),
                ("Median logistics LPI", f"{m_scored['logistics_lpi_score'].median():.2f}/5", "World Bank LPI"),
            ])

            c1, c2 = st.columns([1.45, 1], gap="large")
            with c1:
                plot_df = m_scored.copy()
                plot_df["gdp_total_bn"] = plot_df["gdp_total_usd"] / 1e9
                fig = px.scatter(
                    plot_df, x="gdp_per_capita_usd", y="market_opportunity_score",
                    size="gdp_total_usd", size_max=42, color="region",
                    hover_name="country",
                    hover_data={
                        "gdp_per_capita_usd": ":$,.0f", "population_total": ":,.0f",
                        "internet_users_pct": ":.1f%", "logistics_lpi_score": ":.2f",
                        "gdp_total_bn": ":.0f",
                    },
                    color_discrete_sequence=PALETTE, opacity=0.82,
                )
                fig.update_xaxes(type="log", dtick=1, tickformat=",.0f", title="GDP per capita (USD, log scale)", tickprefix="$")
                fig.update_yaxes(title="Market opportunity score (0–100)", range=[0, 100])
                fig.update_layout(legend_title=None)
                fig = style_fig(fig, height=470, title="Market opportunity map")
                fig.update_layout(
                    legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="left", x=0, font=dict(size=10)),
                    margin=dict(l=10, r=12, t=52, b=105),
                )
                st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
                st.markdown(
                    '<div class="note">Bubble size uses total GDP (population × GDP per capita). Scores are percentile ranks across '
                    'complete-case economies, so they show relative attractiveness rather than absolute market size.</div>',
                    unsafe_allow_html=True,
                )

            with c2:
                scored_label = {row.iso3: row.country for row in priority.itertuples() if pd.notna(row.country)}
                options = [iso for iso in priority["iso3"] if iso in scored_label]
                default_idx = options.index(priority.iloc[0]["iso3"]) if priority.iloc[0]["iso3"] in options else 0
                sel_iso = st.selectbox(
                    "Radar profile: compare a market with the median economy",
                    options, index=default_idx,
                    format_func=lambda x: scored_label.get(x, x),
                )
                row = priority[priority["iso3"] == sel_iso].iloc[0]
                pillar_cols = [
                    "market_size_score", "purchasing_power_score", "digital_readiness_score",
                    "logistics_score", "trade_openness_score",
                ]
                pillar_labels = ["Size", "Purchasing", "Digital", "Logistics", "Open"]
                vals = [float(row[c]) for c in pillar_cols]
                med_vals = [float(markets[c].median()) for c in pillar_cols]
                fig = go.Figure()
                fig.add_trace(go.Scatterpolar(
                    r=vals + vals[:1], theta=pillar_labels + pillar_labels[:1], fill="toself",
                    name=str(row["country"]), line=dict(color=TEAL, width=2.5), fillcolor="rgba(21,122,118,.24)",
                ))
                fig.add_trace(go.Scatterpolar(
                    r=med_vals + med_vals[:1], theta=pillar_labels + pillar_labels[:1], fill="toself",
                    name="Median economy", line=dict(color="#9AA9B8", width=1.5, dash="dot"),
                    fillcolor="rgba(154,169,184,.08)",
                ))
                fig = style_fig(fig, height=470, show_legend=True)
                fig.update_layout(
                    title=dict(text=f"{row['country']} · {row['priority_score']:.1f} / 100", font=dict(size=15, color=NAVY), x=0.02, xanchor="left"),
                    polar=dict(
                        domain=dict(x=[0.18, 0.82], y=[0.12, 0.90]),
                        radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=9), gridcolor="#E3EAF1"),
                        angularaxis=dict(tickfont=dict(size=10)),
                    ),
                    legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5, font=dict(size=10)),
                    margin=dict(l=10, r=10, t=46, b=42),
                )
                st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
                st.markdown(
                    f'<div class="note">8 oz shipping rate: <b>${row["rate_8oz_usd"]:.2f}</b> · World Bank income group: '
                    f'<b>{row["income_level"]}</b> · historical retail revenue in dataset: <b>£{row["retail_revenue_gbp"]:,.0f}</b></div>',
                    unsafe_allow_html=True,
                )

        st.write("")
        st.markdown("#### Priority ranking — 40 scoreable ePacket destinations")
        st.markdown(
            '<div class="note">Priority score = 60% macro opportunity + 25% historical retail demand signal + 15% shipping cost '
            '(cheaper 8 oz rate scores higher). Tier 1 = top 5, Tier 2 = ranks 6–12. '
            'Gibraltar (41st rate-card destination) has no World Bank macro record, so it stays in the shipping analysis only.</div>',
            unsafe_allow_html=True,
        )
        show_cols = [
            "priority_rank", "country", "iso3", "tier", "priority_score", "market_opportunity_score",
            "gdp_per_capita_usd", "population_total", "internet_users_pct", "logistics_lpi_score",
            "retail_revenue_gbp", "rate_8oz_usd", "rate_16oz_usd", "zone",
        ]
        table = priority[show_cols].copy()
        st.dataframe(
            table, hide_index=True, height=430,
            column_config={
                "priority_rank": st.column_config.NumberColumn("#", width="small"),
                "country": st.column_config.TextColumn("Market"),
                "iso3": st.column_config.TextColumn("ISO3", width="small"),
                "tier": st.column_config.TextColumn("Tier", width="small"),
                "priority_score": st.column_config.ProgressColumn("Priority score", min_value=0, max_value=100, format="%.1f"),
                "market_opportunity_score": st.column_config.NumberColumn("Opportunity", format="%.1f"),
                "gdp_per_capita_usd": st.column_config.NumberColumn("GDP / capita", format="$%d"),
                "population_total": st.column_config.NumberColumn("Population", format="%d"),
                "internet_users_pct": st.column_config.NumberColumn("Internet %", format="%.1f%%"),
                "logistics_lpi_score": st.column_config.NumberColumn("LPI (1–5)", format="%.2f"),
                "retail_revenue_gbp": st.column_config.NumberColumn("Retail history", format="£%d"),
                "rate_8oz_usd": st.column_config.NumberColumn("Ship 8 oz", format="$%.2f"),
                "rate_16oz_usd": st.column_config.NumberColumn("Ship 16 oz", format="$%.2f"),
                "zone": st.column_config.NumberColumn("Zone", width="small"),
            },
        )

        with st.expander("Scoring methodology & full 150-economy opportunity ranking"):
            st.markdown(
                """
                **Opportunity pillars (percentile rank 0–100 across complete-case economies):**
                Market size 18% · Purchasing power 25% · Digital readiness 20% (60% internet users + 40% mobile subscriptions)
                · Logistics performance 27% (World Bank LPI) · Trade openness 10% (exports % GDP).

                **Coverage:** 217 economies have World Bank metadata; 150 have all six indicators and enter the score.
                The ePacket rate card covers 41 destinations; 40 have a complete World Bank macro record and enter the final priority list
                (Gibraltar is kept in the shipping analysis only). Economies outside the ePacket card (e.g. UAE, Saudi Arabia)
                appear in the global opportunity table but not in the shipping-adjusted ranking.
                """
            )
            show_all = m.sort_values("market_opportunity_score", ascending=False)[[
                "opportunity_rank", "country", "iso3", "region", "income_level", "market_opportunity_score",
                "market_size_score", "purchasing_power_score", "digital_readiness_score", "logistics_score",
                "trade_openness_score", "gdp_per_capita_usd", "population_total",
            ]].copy()
            st.dataframe(show_all, hide_index=True, height=350)

    # ------------------------------------------------------------------
    # TAB 3 — PRODUCTS & PRICING
    # ------------------------------------------------------------------
    with tabs[2]:
        st.markdown("#### Which categories drive revenue — and where do they have momentum?")
        major = cat[cat["revenue_share_pct"] >= 5].sort_values("yoy_growth_pct", ascending=False)
        fastest = major.iloc[0]
        kpi_grid([
            ("Largest category", str(cat.iloc[0]["category"]), f"{cat.iloc[0]['revenue_share_pct']:.1f}% of revenue"),
            ("Fastest-growing major category", str(fastest["category"]), f"{fastest['yoy_growth_pct']:+.1f}% YoY"),
            ("Kitchen & Dining growth", "+14.3%", "2011 vs 2010, Jan–Nov"),
            ("Median unit price", f"£{cat['median_unit_price_gbp'].median():.2f}", "across categories"),
        ])

        c1, c2 = st.columns([1.15, 1], gap="large")
        with c1:
            fig = px.scatter(
                cat, x="yoy_growth_pct", y="revenue_gbp", size="unique_products", color="category",
                hover_name="category", hover_data={"revenue_share_pct": ":.1f%", "yoy_growth_pct": ":+.1f%", "median_unit_price_gbp": "£%.2f"},
                size_max=46, color_discrete_sequence=PALETTE, text="category",
            )
            fig.update_traces(textposition="top center", textfont=dict(size=9), cliponaxis=False)
            fig.add_vline(x=0, line_dash="dash", line_color="#9AA9B8")
            fig.update_xaxes(title="Revenue growth 2011 vs 2010 (Jan–Nov, %)", ticksuffix="%")
            fig.update_yaxes(title="Revenue (GBP)", tickprefix="£", tickformat="~s")
            fig.update_layout(showlegend=False)
            st.plotly_chart(style_fig(fig, height=430, show_legend=False, title="Category momentum map"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Kitchen & Dining (25.4% of revenue, +14.3%) and Bags & Accessories (9.7%, +10.9%) combine scale with growth. '
                'Cards & Stationery (−8.9%), Lighting (−12.4%) and Garden & Outdoor (−25.8%) are losing momentum.</div>',
                unsafe_allow_html=True,
            )
        with c2:
            disp = cat.sort_values("revenue_share_pct", ascending=False).copy()
            fig = px.bar(
                disp, x="revenue_share_pct", y="category", orientation="h", color="yoy_growth_pct",
                color_continuous_midpoint=0, color_continuous_scale=[CORAL, "#F6E7C8", TEAL],
                hover_data={"revenue_gbp": ":,.0f", "yoy_growth_pct": ":+.1f%", "median_unit_price_gbp": "£%.2f"},
            )
            fig.update_layout(coloraxis_colorbar=dict(title="YoY %", thickness=12), yaxis_title=None, xaxis_title="Revenue share (%)")
            fig.update_yaxes(categoryorder="total ascending", tickfont=dict(size=9))
            fig = style_fig(fig, height=430, title="Revenue share vs YoY growth")
            fig.update_layout(margin=dict(l=118, r=8, t=52, b=45))
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

        st.write("")
        st.markdown("#### Do prices vary across markets?")
        p1, p2 = st.columns([1, 1.15], gap="large")
        with p1:
            price_index = (
                country[(country["Country"] != "United Kingdom") & (country["line_items"] >= 500)]
                .dropna(subset=["like_for_like_price_index_vs_uk"])
                .sort_values("like_for_like_price_index_vs_uk", ascending=False)
                .head(15)
            )
            fig = px.bar(
                price_index.sort_values("like_for_like_price_index_vs_uk"),
                x="like_for_like_price_index_vs_uk", y="Country", orientation="h",
                color="like_for_like_price_index_vs_uk", color_continuous_scale=[BLUE, "#EEF2F6", CORAL],
                hover_data={"revenue_gbp": ":,.0f", "orders": ",d"},
            )
            fig.add_vline(x=100, line_dash="dash", line_color=NAVY)
            fig.update_layout(coloraxis_showscale=False, xaxis_title="Like-for-like price index vs UK (UK = 100)", yaxis_title=None)
            st.plotly_chart(style_fig(fig, height=430, show_legend=False, title="Price index vs UK"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Index = revenue-weighted median unit-price ratio vs UK within the same category, so differences are not '
                'driven by a market buying different product mixes. Ireland (+5.5%) and Italy (+3.7%) pay a premium; '
                'Netherlands (−33%) and Sweden (−27%) buy at much lower realised prices.</div>',
                unsafe_allow_html=True,
            )
        with p2:
            cats_available = list(pcm["category"].dropna().unique())
            default_cat = "Kitchen & Dining" if "Kitchen & Dining" in cats_available else cats_available[0]
            sel_cat = st.selectbox("Inspect one category", cats_available, index=cats_available.index(default_cat))
            sub = pcm[pcm["category"] == sel_cat].sort_values("price_index_vs_uk")
            fig = px.bar(
                sub, x="price_index_vs_uk", y="Country", orientation="h",
                color="price_index_vs_uk", color_continuous_scale=[BLUE, "#EEF2F6", CORAL],
                hover_data={"median_unit_price_gbp": "£%.2f", "uk_median_price": "£%.2f", "line_items": ",d"},
                text="price_index_vs_uk",
            )
            fig.update_traces(texttemplate="%{text:.0f}", textposition="outside", cliponaxis=False)
            fig.add_vline(x=100, line_dash="dash", line_color=NAVY)
            fig.update_layout(coloraxis_showscale=False, xaxis_title=f"Median price index vs UK (UK = 100) · UK median £{sub['uk_median_price'].iloc[0]:.2f}", yaxis_title=None)
            fig.update_xaxes(range=[0, max(125, sub["price_index_vs_uk"].max() + 15)])
            st.plotly_chart(style_fig(fig, height=430, show_legend=False, title=f"{sel_cat} · price index"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Based on line items in the top-14 markets with at least 40 lines per category. Within-category product mix '
                'still differs, so use the index as a directional pricing signal, not a like-for-like SKU comparison.</div>',
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown("#### Product sourcing signal: price level vs shipping burden")
        b1, b2 = st.columns([1.25, 1], gap="large")
        with b1:
            fig = px.scatter(
                burden, x="median_price_usd", y="ship_share_8oz_pct", size="products", color="ship_share_8oz_pct",
                color_continuous_scale=[TEAL, GOLD, CORAL], hover_name="category",
                hover_data={"median_price_usd": ":$,.2f", "ship_share_8oz_pct": ":.1f%", "ship_share_16oz_pct": ":.1f%"},
                size_max=38,
            )
            fig.add_hline(y=20, line_dash="dash", line_color="#9AA9B8", annotation_text="20% of price", annotation_position="top left")
            fig.update_xaxes(type="log", title="Category median price (USD, log scale)", tickprefix="$")
            fig.update_yaxes(title="8 oz shipping as % of median price", ticksuffix="%", range=[0, 250])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(style_fig(fig, height=430, show_legend=False, title="Shipping affordability by category"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">DummyJSON catalogue (194 products, 24 categories, USD). At the median 8 oz ePacket rate of $9.34, '
                'high-ticket categories such as laptops, smartphones and furniture absorb &lt;5% shipping cost, while low-ticket '
                'kitchen accessories, beauty and groceries lose 70–90% of unit price to a single parcel.</div>',
                unsafe_allow_html=True,
            )
        with b2:
            bshow = burden.sort_values("ship_share_8oz_pct").head(14)[
                ["category", "median_price_usd", "ship_share_8oz_pct", "ship_share_16oz_pct"]
            ].sort_values("ship_share_8oz_pct", ascending=False)
            fig = px.bar(
                bshow, x="ship_share_8oz_pct", y="category", orientation="h",
                color="ship_share_8oz_pct", color_continuous_scale=[TEAL, GOLD, CORAL],
                hover_data={"median_price_usd": ":$,.2f", "ship_share_16oz_pct": ":.1f%"},
                text="ship_share_8oz_pct",
            )
            fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside", cliponaxis=False)
            fig.update_layout(coloraxis_showscale=False, xaxis_title="Shipping share of median price at 8 oz (%)", yaxis_title=None)
            fig.update_xaxes(range=[0, max(bshow["ship_share_8oz_pct"].max() + 15, 100)])
            st.plotly_chart(style_fig(fig, height=430, show_legend=False, title="Least shipping-affordable"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Categories below ~20% shipping share can ship profitably as single units; '
                'categories above 50% need multi-item bundles, lower-cost fulfilment or local warehousing.</div>',
                unsafe_allow_html=True,
            )

        with st.expander("Top 15 products by revenue & full category table"):
            top15 = products.head(15)[[
                "StockCode", "description", "category", "units", "revenue_gbp", "median_unit_price_gbp", "countries_sold", "top_country",
            ]].copy()
            st.dataframe(top15, hide_index=True)
            st.dataframe(cat, hide_index=True)

    # ------------------------------------------------------------------
    # TAB 4 — LOGISTICS & SHIPPING
    # ------------------------------------------------------------------
    with tabs[3]:
        st.markdown("#### How do shipping costs scale with parcel weight and destination?")
        fit = ep_analysis["pooled_linear_fit"]
        kpi_grid([
            ("Weight slope", f"${fit['slope_usd_per_lb']:.2f}/lb", f"${fit['slope_usd_per_oz']:.2f} per oz"),
            ("Fixed base fee", f"${fit['intercept_usd']:.2f}", "intercept at 0 lb"),
            ("Linear fit R²", f"{fit['r2']:.2f}", "pooled across 41 destinations"),
            ("Median 8 oz rate", f"${ep_analysis['median_rate_8oz_usd']:.2f}", "0.5 lb parcel"),
            ("Median 16 oz rate", f"${ep_analysis['median_rate_16oz_usd']:.2f}", "1.0 lb parcel"),
            ("Median 4.4 lb rate", f"${ep_analysis.get('median_rate_70_4oz_usd', 36.40):.2f}", "70.4 oz parcel"),
        ])

        name_map = priority.set_index("iso3")["country"].to_dict()
        iso_options = list(ship_summary.sort_values(["zone", "country_label"])["iso3"])
        default_isos = [x for x in ["DEU", "NLD", "SWE", "SGP", "GBR"] if x in iso_options]
        selected_isos = st.multiselect(
            "Destinations to compare (from the 41-country rate card)",
            iso_options, default=default_isos,
            format_func=lambda x: f"{name_map.get(x, x)} (Zone {int(ship_summary.loc[ship_summary['iso3']==x, 'zone'].iloc[0])})",
        )

        c1, c2 = st.columns([1.25, 1], gap="large")
        with c1:
            plot_df = tidy[tidy["iso3"].isin(selected_isos)].copy()
            plot_df["market"] = plot_df["iso3"].map(lambda x: name_map.get(x, x))
            if plot_df.empty:
                st.info("Select at least one destination.")
            else:
                fig = px.line(
                    plot_df, x="weight_lb", y="rate_usd", color="market",
                    color_discrete_sequence=PALETTE, hover_data={"weight_oz": ":.1f", "zone": True},
                )
                fig.update_traces(line=dict(width=2.6))
                fig.update_layout(xaxis_title="Parcel weight (lb)", yaxis_title="Shipping rate (USD)", legend_title=None)
                fig.update_yaxes(tickprefix="$")
                fig = style_fig(fig, height=455, title="ePacket rate curves")
                fig.update_layout(
                    legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="left", x=0, font=dict(size=10)),
                    margin=dict(l=10, r=12, t=52, b=86),
                )
                st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
                st.markdown(
                    '<div class="note">Each destination follows an almost perfect straight line within its zone (per-country R² ≈ 1.00): '
                    'the tariff is essentially a fixed handling fee plus a constant per-ounce rate. Pooled across 41 countries, '
                    'R² = 0.72 because zones differ in both base fee and slope.</div>',
                    unsafe_allow_html=True,
                )
        with c2:
            fig = px.scatter(
                ship_summary, x="rate_8oz_usd", y="slope_usd_per_lb", color="zone",
                hover_name="country_label", hover_data={"rate_16oz_usd": ":$.2f", "cost_multiple_70_4_vs_1oz": ":.1f"},
                color_continuous_scale="Tealgrn", size="rate_70_4oz_usd", size_max=30,
            )
            fig.update_xaxes(title="8 oz rate (USD)", tickprefix="$")
            fig.update_yaxes(title="Marginal cost per lb (USD)", tickprefix="$")
            fig.update_layout(coloraxis_colorbar=dict(title="Zone"))
            st.plotly_chart(style_fig(fig, height=420, title="Zone tariffs: base fee vs slope"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Zone 1 (Canada) has a high fixed fee but the flattest slope ($4.80/lb); Zone 3/4 destinations have '
                'low entry rates ($3.75–$3.94 for 1 oz) but steep slopes ($12.8–$13.0/lb), so heavy parcels become expensive fast.</div>',
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown("#### The weight trap for low-ticket products")
        bshow = burden.sort_values("ship_share_8oz_pct", ascending=False).head(12)
        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=bshow["category"], x=bshow["ship_share_8oz_pct"], orientation="h", name="8 oz parcel (0.5 lb)",
            marker_color=CORAL, text=[f"{v:.0f}%" for v in bshow["ship_share_8oz_pct"]], textposition="outside",
        ))
        fig.add_trace(go.Bar(
            y=bshow["category"], x=bshow["ship_share_16oz_pct"], orientation="h", name="16 oz parcel (1.0 lb)",
            marker_color=GOLD, text=[f"{v:.0f}%" for v in bshow["ship_share_16oz_pct"]], textposition="outside",
        ))
        fig.update_layout(barmode="group", xaxis_title="Shipping cost as % of category median price", yaxis_title=None,
                          xaxis_ticksuffix="%", legend=dict(orientation="h", y=1.08, x=1, xanchor="right"))
        fig.update_xaxes(range=[0, 360])
        st.plotly_chart(style_fig(fig, height=430, title="Shipping burden by category"), width="stretch", config=PLOT_CONFIG)
        st.markdown(
            f"""
            <div class="insight"><b>Business implication:</b> doubling a parcel from 8 oz to 16 oz raises the median ePacket rate
            from <b>${ep_analysis['median_rate_8oz_usd']:.2f} to ${ep_analysis['median_rate_16oz_usd']:.2f}</b> (+{(ep_analysis['median_rate_16oz_usd']/ep_analysis['median_rate_8oz_usd']-1)*100:.0f}%),
            while a 4.4 lb parcel costs <b>$36.40</b> (median). Because ~58% of the 8 oz cost is a fixed base fee, the winning economics are:
            <b>lightweight products with higher unit value, multi-item bundles that amortise one parcel fee, and regional warehousing for heavy or low-ticket lines.</b></div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("All 41 ePacket destinations · rate summary"):
            disp = ship_summary.copy()
            disp["country"] = disp["iso3"].map(lambda x: name_map.get(x, x))
            st.dataframe(
                disp[["zone", "country", "country_label", "rate_1oz_usd", "rate_8oz_usd", "rate_16oz_usd",
                      "rate_70_4oz_usd", "slope_usd_per_lb", "cost_multiple_70_4_vs_1oz", "r2"]],
                hide_index=True, height=360,
            )

    # ------------------------------------------------------------------
    # TAB 5 — SEASONALITY
    # ------------------------------------------------------------------
    with tabs[4]:
        peak_row = season.sort_values("seasonal_index", ascending=False).iloc[0]
        trough_row = season.sort_values("seasonal_index", ascending=True).iloc[0]
        weekday_tot = weekday_hour.groupby("weekday")["revenue_gbp"].sum()
        hour_tot = weekday_hour.groupby("hour")["revenue_gbp"].sum()
        kpi_grid([
            ("Peak month", str(peak_row["month_name"]), f"index {peak_row['seasonal_index']:.0f} vs avg 100"),
            ("Trough month", str(trough_row["month_name"]), f"index {trough_row['seasonal_index']:.0f}"),
            ("Peak / trough ratio", f"{peak_row['seasonal_index']/trough_row['seasonal_index']:.2f}×", "revenue seasonality"),
            ("Peak weekday", str(weekday_tot.idxmax()), f"£{weekday_tot.max()/1e6:.1f}M revenue"),
            ("Peak hour", f"{int(hour_tot.idxmax())}:00", f"£{hour_tot.max()/1e6:.1f}M revenue"),
        ])

        c1, c2 = st.columns([1.35, 1], gap="large")
        with c1:
            mplot = monthly.copy()
            mplot["year_label"] = mplot["year"].astype(str)
            fig = px.line(
                mplot, x="month", y="revenue_gbp", color="year_label", markers=True,
                color_discrete_map={"2009": "#A7B8C8", "2010": BLUE, "2011": TEAL},
                hover_data={"ym": True, "orders": ":,.0f"},
            )
            fig.update_traces(line=dict(width=2.8), marker=dict(size=6))
            fig.update_xaxes(tickmode="array", tickvals=list(range(1, 13)), ticktext=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], title=None)
            fig.update_yaxes(title="Revenue (GBP)", tickprefix="£", tickformat="~s")
            fig.update_layout(legend_title="Year")
            fig = style_fig(fig, height=400, title="Monthly revenue rhythm")
            fig.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.20, xanchor="left", x=0, font=dict(size=10)),
                margin=dict(l=10, r=12, t=52, b=72),
            )
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">2011-12 is excluded because the dataset stops on 9 Dec 2011. 2009-12 is the first complete month.</div>',
                unsafe_allow_html=True,
            )
        with c2:
            colors = [CORAL if v >= 120 else (TEAL if v >= 85 else "#9FB3C4") for v in season["seasonal_index"]]
            fig = go.Figure(go.Bar(
                x=season["month_name"], y=season["seasonal_index"], marker_color=colors,
                text=[f"{v:.0f}" for v in season["seasonal_index"]], textposition="outside", cliponaxis=False,
            ))
            fig.add_hline(y=100, line_dash="dash", line_color="#9AA9B8")
            fig.update_layout(yaxis_title="Revenue index (avg month = 100)", xaxis_title=None, yaxis_range=[0, 215])
            st.plotly_chart(style_fig(fig, height=380, show_legend=False, title="Calendar-month seasonal index"), width="stretch", config=PLOT_CONFIG)

        st.write("")
        c3, c4 = st.columns([1.05, 1.25], gap="large")
        with c3:
            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            piv = weekday_hour.pivot_table(index="weekday_num", columns="hour", values="revenue_gbp", aggfunc="sum").fillna(0)
            piv = piv.reindex(index=range(7), fill_value=0)
            fig = go.Figure(go.Heatmap(
                z=piv.values, x=list(piv.columns), y=days,
                colorscale=[[0, "#F1F5F9"], [0.35, "#A8DAD5"], [0.7, "#2A9D8F"], [1, "#0B4F4B"]],
                colorbar=dict(title="Revenue (£)"),
            ))
            fig.update_layout(xaxis_title="Hour of day", yaxis_title=None)
            st.plotly_chart(style_fig(fig, height=370, title="Orders by weekday × hour"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Orders concentrate Monday–Friday, 10:00–14:00; Thursday is the strongest day and Saturday is almost closed '
                '(typical B2B wholesale ordering pattern).</div>',
                unsafe_allow_html=True,
            )
        with c4:
            piv = cat_month.pivot_table(index="category", columns="month", values="seasonal_index", aggfunc="mean").fillna(100)
            piv = piv.loc[cat.sort_values("revenue_gbp", ascending=False)["category"].values]
            fig = go.Figure(go.Heatmap(
                z=piv.values, x=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
                y=piv.index, zmid=100, colorscale=[[0, "#F2A65A"], [0.5, "#F7F7F7"], [1, "#157A76"]],
                colorbar=dict(title="Index"),
            ))
            fig.update_layout(xaxis_title=None, yaxis_title=None)
            st.plotly_chart(style_fig(fig, height=370, title="Category seasonal index"), width="stretch", config=PLOT_CONFIG)
            st.markdown(
                '<div class="note">Christmas & Seasonal and Home Decor spike in Sep–Nov; Kitchen & Dining is steadier with a Nov peak. '
                'Plan stock inward by August–September to capture the Nov peak.</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            """
            <div class="insight"><b>Operating calendar:</b> November revenue is 2.76× February (index 183 vs 66), and Sep–Nov
            together index above 120. Build inventory and launch ads by late August, staff customer service for Mon–Fri 10:00–14:00,
            and use Jan–Feb and Apr for clearance / new product testing rather than paid acquisition.</div>
            """,
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------------
    # TAB 6 — DATA QUALITY
    # ------------------------------------------------------------------
    with tabs[5]:
        st.markdown("#### Data quality, cleaning and source lineage")
        rp = rq.get("raw_profile", {})
        kpi_grid([
            ("Raw transaction rows", f"{rq['raw_rows']:,}", "2 Excel sheets"),
            ("Final analysis rows", f"{rq['analysis_rows']:,}", f"{rq['analysis_rows']/rq['raw_rows']*100:.1f}% retained"),
            ("Duplicates removed", f"{rq['duplicate_rows_removed']:,}", "exact duplicate records"),
            ("Invalid / fee rows removed", f"{rq['cancellation_rows_removed'] + rq['nonpositive_quantity_rows_removed'] + rq['nonpositive_price_rows_removed'] + rq['non_product_rows_removed']:,}", "cancellations, ≤0 qty/price, non-products"),
            ("Missing Customer ID", f"{rq['missing_customer_id_rows_retained']:,}", "retained in sales, excluded from customer counts"),
        ])

        stages = [
            ("Raw rows", rq["raw_rows"]),
            ("After de-duplication", rq["raw_rows"] - rq["duplicate_rows_removed"]),
            ("After cancellation removal", rq["raw_rows"] - rq["duplicate_rows_removed"] - rq["cancellation_rows_removed"]),
            ("After invalid qty / price", rq["raw_rows"] - rq["duplicate_rows_removed"] - rq["cancellation_rows_removed"]
             - rq["nonpositive_quantity_rows_removed"] - rq["nonpositive_price_rows_removed"] - rq["missing_description_rows_removed"]),
            ("After non-product fees", rq["raw_rows"] - rq["duplicate_rows_removed"] - rq["cancellation_rows_removed"]
             - rq["nonpositive_quantity_rows_removed"] - rq["nonpositive_price_rows_removed"] - rq["missing_description_rows_removed"]
             - rq["non_product_rows_removed"]),
            ("Final analysis table", rq["analysis_rows"]),
        ]
        labels = [s[0] for s in stages]
        vals = [s[1] for s in stages]
        fig = go.Figure(go.Funnel(
            y=labels, x=vals, text=[f"{v/1_000_000:.2f}M" for v in vals],
            textinfo="text+percent initial",
            marker=dict(color=[TEAL, "#2A8C88", "#4FA6A1", "#7FC0BC", "#A8D8D4", NAVY]),
            connector=dict(line=dict(color="#C9D6E2", width=1)),
        ))
        fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=360)
        st.plotly_chart(style_fig(fig, height=360, show_legend=False, title="Cleaning funnel"), width="stretch", config=PLOT_CONFIG)

        stats_table = pd.DataFrame([
            {"Step": "Raw rows loaded (2 sheets)", "Rows": rq["raw_rows"], "Action / note": "Year 2009-2010 + Year 2010-2011"},
            {"Step": "Duplicate records", "Rows": rq["duplicate_rows_removed"], "Action / note": "Removed exact duplicates"},
            {"Step": "Cancellation invoices (C…)", "Rows": rq["cancellation_rows_removed"], "Action / note": "Removed returns / cancellations"},
            {"Step": "Quantity ≤ 0", "Rows": rq["nonpositive_quantity_rows_removed"], "Action / note": "Removed invalid quantities"},
            {"Step": "Price ≤ 0", "Rows": rq["nonpositive_price_rows_removed"], "Action / note": "Removed zero / negative prices"},
            {"Step": "Missing description", "Rows": rp.get("raw_missing_description_rows", rq["raw_rows"]), "Action / note": "4,382 raw rows had blank description; all removed by the filters above"},
            {"Step": "Non-product fee lines", "Rows": rq["non_product_rows_removed"], "Action / note": "POST, DOT, M, AMAZONFEE, ADJUST…"},
            {"Step": "Extreme outliers", "Rows": rq["extreme_outlier_rows_excluded"], "Action / note": f"Qty >10,000 or price >£500; £{rq['extreme_outlier_revenue_excluded_gbp']:,.0f} excluded"},
            {"Step": "Partial final month", "Rows": rq["partial_final_month_rows_excluded"], "Action / note": "Dec 2011 stops on 9 Dec → excluded"},
            {"Step": "Final analysis dataset", "Rows": rq["analysis_rows"], "Action / note": f"{rq['analysis_period']} · £{rq['analysis_revenue_gbp']:,.0f} revenue"},
        ])
        st.dataframe(stats_table, hide_index=True, height=390)

        st.write("")
        st.markdown("#### Source lineage")
        sources = [
            ("World Bank Open Data API", "10 indicators (population, GDP/capita, internet, mobile, urban, LPI, FX, PPP, inflation, exports) · 217 economies · latest 2018–2025", "api.worldbank.org/v2"),
            ("open.er-api.com", f"Live USD exchange rates · {quality['sources'].get('exchange_rates', {}).get('currencies', 166)} currencies · snapshot {quality['sources'].get('exchange_rates', {}).get('time_last_update_utc', '')}", "open.er-api.com/v6/latest/USD"),
            ("DummyJSON Products API", "194 products · 24 categories · prices in USD · used for price bands and shipping-burden scenarios", "dummyjson.com/products"),
            ("eFulfillment Service 2025 ePacket card", "41 destinations · 14 zones · 71 weight tiers (1–70.4 oz) · USD rates", "efulfillmentservice.com"),
            ("UCI Online Retail II", f"{rq['raw_rows']:,} rows · 2009-12 to 2011-12 · UK giftware retailer · {rp.get('raw_unique_stockcodes', '—'):,} stock codes", "archive.ics.uci.edu/dataset/502"),
        ]
        s1, s2, s3 = st.columns(3)
        for i, (name, meta_text, url) in enumerate(sources):
            target = [s1, s2, s3, s1, s2][i]
            with target:
                st.markdown(
                    f'<div class="source-card"><div class="s-name">{name}</div>'
                    f'<div class="s-meta">{meta_text}<br>{url}</div></div>',
                    unsafe_allow_html=True,
                )

        st.markdown("#### Documented limitations & responsible-use notes")
        st.markdown(
            """
            - **Retail history is a UK giftware wholesaler (2009–2011), not a Chinese exporter.** It is used as a real demand and seasonality proxy, not as direct market-size evidence. Currency is GBP and prices include wholesale quantity discounts.
            - **Customer ID is missing on 228,488 valid lines (~13% of revenue).** These lines stay in sales and units (they are real invoices) but are excluded from customer counts, so customer counts are a lower bound.
            - **DummyJSON `weight` field ranges 1–10 with no documented unit**, so it is not used as physical weight. Shipping burden is computed with explicit parcel-weight scenarios (4 / 8 / 16 oz) against median USD prices.
            - **ePacket rates are 2025 US-origin fulfilment rates**, not China Post quotes. They are a consistent, real benchmark for how weight and zone drive small-parcel pricing; actual China-origin quotes should be substituted before pricing decisions.
            - **World Bank indicators use the latest available year** (mostly 2024–2025, LPI 2022); country coverage differs by indicator, and 150 of 217 economies have complete data for scoring. Percentile scores are relative and should be refreshed periodically.
            - **Category classification** is a transparent keyword rule on product descriptions (10 categories, 9.4% of revenue falls into “Other Gift & Everyday”). It is directional, not an official taxonomy.
            """
        )

        with st.expander("Reproduce this project from raw data"):
            st.code(
                "python src/collect_data.py   # download / snapshot 5 public sources\n"
                "python src/preprocess.py     # clean + aggregate all datasets\n"
                "python src/analyze.py        # country panel, scores, priority ranking\n"
                "python -m pytest -q          # run data-quality unit tests\n"
                "streamlit run app.py         # launch this dashboard",
                language="powershell",
            )

    st.markdown(
        '<div class="note" style="text-align:center; margin-top: 26px;">Cross-Border E-commerce Intelligence Platform · '
        'Data Engineering Session 6 · Built with Streamlit, Plotly and public data.</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()