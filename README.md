# Cross-Border E-commerce Intelligence Platform

**Data Engineering · Session 6 · Author: 张家好**

A working prototype that turns five real public data sources into a market-entry and product-prioritisation decision for a Chinese small-parcel exporter.

The project covers the full pipeline: **collect → clean → integrate → analyse → visualise → recommend**. The interactive dashboard is built with Streamlit and Plotly.

**Deliverables:** a working Streamlit dashboard (`app.py`), a 10-page PDF business report (`reports/Cross-Border_E-commerce_Insight_Report.pdf`), and the reproducible pipeline below.

---

## 1. What it answers

1. **Which overseas markets offer the best opportunities?** — a transparent 5-pillar opportunity score plus a shipping- and demand-adjusted priority ranking for 40 ePacket destinations.
2. **Which product categories perform well?** — 10 giftware categories ranked by revenue, growth, seasonality and price level.
3. **How do product prices vary across markets?** — like-for-like category-controlled price index versus the UK.
4. **How do shipping costs relate to parcel weight?** — ePacket weight curves, zone slopes, fixed base fee and shipping-burden scenarios by category.
5. **Are there seasonal patterns?** — calendar-month index, weekday × hour heatmap and category seasonality.

**Final recommendation in one line:** start with **Singapore, Hong Kong, Sweden, Germany and the Netherlands**; scale into **the UK, Ireland, France, Switzerland, Japan and Denmark**; focus on **Kitchen & Dining, Home Decor, Bags & Accessories and Christmas & Seasonal**, bundled to amortise the fixed parcel fee.

---

## 2. Data sources (all real, publicly available)

| Source | What is used | Size / snapshot | Role |
|---|---|---|---|
| **UCI Online Retail II** | Real UK online giftware transactions, 2009-12 to 2011-12 | 1,067,371 rows · 5,305 stock codes · 43 countries | Demand, category, price and seasonality history |
| **World Bank Open Data API** | 10 indicators: population, GDP per capita, internet users, mobile subs, urbanisation, LPI, FX, PPP, inflation, exports % GDP | 217 economies · latest 2018–2025 | Market opportunity scoring |
| **eFulfillment Service 2025 ePacket rate card** | 41 destinations, 14 zones, 71 weight tiers (1–70.4 oz) in USD | 2,911 rate points | Weight–cost elasticity and shipping burden |
| **DummyJSON Products API** | 194 products, 24 categories, prices/discounts/ratings in USD | Snapshot embedded in raw data | Catalogue price bands and shipping-to-price scenarios |
| **open.er-api.com** | Live USD exchange rates | 166 currencies · snapshot 2026-12-18 | FX context snapshot |

Raw snapshots are saved under `data/raw/` by the collection script (not committed to git because of the 45 MB Excel workbook). Processed aggregates are committed under `data/processed/` so the dashboard runs immediately after cloning.

---

## 3. Pipeline architecture

```
src/collect_data.py ──► data/raw/            (API snapshots, HTML table, Excel download)
        │
src/preprocess.py  ──► data/processed/       (cleaning, category rules, aggregates, shipping melt)
        │
src/analyze.py     ──► data/processed/       (country panel, 5-pillar scores, priority ranking)
        │
app.py             ──► Streamlit dashboard  (6 tabs: Overview → Data Quality)
```

### Cleaning decisions (Online Retail II)

| Step | Rows | Treatment |
|---|---:|---|
| Raw transaction rows (2 sheets) | 1,067,371 | — |
| Exact duplicates | 34,335 | Removed |
| Cancellation invoices (`C…`) | 19,104 | Removed |
| Quantity ≤ 0 | 3,393 | Removed |
| Price ≤ 0 | 2,626 | Removed |
| Missing description | 4,382 in raw | All removed by the filters above (0 remain) |
| Non-product fee lines (`POST`, `DOT`, `M`, `AMAZONFEE`, `ADJUST…`) | 4,354 | Removed |
| Extreme outliers (qty > 10,000 or price > £500) | 10 | Excluded from KPI tables; £125,858 excluded |
| Partial final month (Dec 2011 stops on 9 Dec) | 24,756 | Excluded from analysis |
| **Final analysis dataset** | **978,793** | 2009-12 to 2011-11 · £18,916,296 revenue · 5,825 known customers |

Other quality notes:

- **Missing Customer ID** on 228,488 valid lines (~13% of revenue) is retained in sales totals but excluded from customer counts, so customer counts are a lower bound.
- Product descriptions are classified into 10 transparent keyword categories; 9.4% of revenue falls into “Other Gift & Everyday”.
- DummyJSON’s `weight` field ranges 1–10 with no documented unit, so it is **not** used as physical weight. Shipping burden uses explicit parcel scenarios (4 / 8 / 16 oz).
- ePacket rates are 2025 US-origin fulfilment rates — a consistent real benchmark for weight/zone pricing, not China Post quotes.

---

## 4. Scoring methodology

### 4.1 Market opportunity score (0–100)

Percentile ranks across the **150 complete-case economies** (out of 217 with World Bank metadata):

| Pillar | Weight | Indicator |
|---|---:|---|
| Market size | 18% | GDP total = GDP per capita × population |
| Purchasing power | 25% | GDP per capita (current USD) |
| Digital readiness | 20% | 60% internet users + 40% mobile subscriptions per 100 |
| Logistics performance | 27% | World Bank Logistics Performance Index (1–5) |
| Trade openness | 10% | Exports % of GDP |

### 4.2 Priority ranking (40 scoreable ePacket destinations)

`Priority score = 60% × market opportunity + 25% × historical retail demand percentile + 15% × shipping cost score`

The shipping cost score rewards cheaper 8 oz rates. Gibraltar appears in the rate card but has no World Bank macro record, so it stays in the logistics analysis only.

---

## 5. Key findings

### 5.1 Markets

| Rank | Market | Priority | Opportunity | Retail history (GBP) | 8 oz ship | Tier |
|---:|---|---:|---:|---:|---:|---|
| 1 | Singapore | 84.7 | 94.4 | 13,158 | $7.93 | Tier 1 |
| 2 | Hong Kong SAR, China | 83.3 | 89.2 | 13,666 | $7.83 | Tier 1 |
| 3 | Sweden | 83.1 | 87.8 | 86,081 | $8.58 | Tier 1 |
| 4 | Germany | 82.4 | 87.5 | 376,265 | $9.57 | Tier 1 |
| 5 | Netherlands | 81.3 | 91.9 | 538,045 | $11.40 | Tier 1 |
| 6 | Switzerland | 79.2 | 92.6 | 94,025 | $11.40 | Tier 2 |
| 7 | United Kingdom | 78.6 | 81.8 | 16,113,343 | $10.15 | Tier 2 |
| 8 | Ireland | 78.5 | 86.2 | 625,928 | $11.40 | Tier 2 |
| 9 | France | 76.9 | 78.8 | 304,947 | $9.56 | Tier 2 |
| 10 | Japan | 76.4 | 79.0 | 43,024 | $8.44 | Tier 2 |

- **Tier 1 (test & learn):** Singapore, Hong Kong, Sweden, Germany, Netherlands — strongest blend of purchasing power, digital readiness, logistics and low parcel cost.
- **Tier 2 (scale):** Switzerland, UK, Ireland, France, Japan, Denmark, Korea — larger historical demand or high income; UK is the largest sales-evidence market but scores lower on macro openness/logistics.
- **Sensitivity:** weighting historical demand equally to opportunity (40/40/20) keeps Sweden, Germany, Hong Kong and Singapore in the top four and moves the UK from #8 to #5 — the core recommendation is robust.
- **Historical export demand:** UK home market £16.1M; top cross-border destinations are Ireland (22.3% of export revenue), Netherlands (19.2%), Germany (13.4%), France (10.9%) and Australia (6.0%). Fastest-growing export markets 2010→2011: Australia +366%, Belgium +72%, Spain +57%, France +40%; Ireland −23%, Sweden −33% and Denmark −59% need attention.

### 5.2 Products and pricing

| Category | Revenue (£) | Share | YoY growth | Median unit price |
|---|---:|---:|---:|---:|
| Kitchen & Dining | 4,795,851 | 25.4% | +14.3% | £2.55 |
| Home Decor | 4,308,756 | 22.8% | +7.2% | £2.51 |
| Cards & Stationery | 2,302,388 | 12.2% | −8.9% | £1.25 |
| Bags & Accessories | 1,826,828 | 9.7% | +10.9% | £2.08 |
| Other Gift & Everyday | 1,782,781 | 9.4% | −15.6% | £1.95 |
| Lighting | 1,647,469 | 8.7% | −12.4% | £2.46 |
| Toys & Games | 977,939 | 5.2% | +1.7% | £2.55 |
| Christmas & Seasonal | 607,732 | 3.2% | +16.3% | £1.63 |
| Garden & Outdoor | 496,670 | 2.6% | −25.8% | £2.10 |
| Jewellery & Wearables | 169,883 | 0.9% | −20.0% | £2.54 |

- **Scale + momentum:** Kitchen & Dining and Bags & Accessories; Christmas & Seasonal is the fastest grower (+16.3%) but small and concentrated in Q4.
- **Declining:** Cards & Stationery, Lighting, Garden & Outdoor and Jewellery & Wearables.
- **Top products:** Regency Cake Stand 3 Tier (£324,596), White Hanging Heart T-Light Holder (£258,783), Jumbo Bag Red White Spotty (£180,454), Party Bunting (£147,400), Assorted Colour Bird Ornament (£127,162).
- **Price variation:** like-for-like price index vs UK (UK = 100) is highest in Ireland (105.5), Italy (103.7), Spain (93.0) and Belgium (91.7), and lowest in the Netherlands (67.0), Denmark (72.5), Sweden (72.6) and France (78.7). Within Kitchen & Dining, Ireland pays 102% of the UK median while the Netherlands and Sweden pay 57%.
- **Shipping affordability:** at the median 8 oz rate of $9.34, high-ticket categories (laptops, smartphones, furniture) lose <5% of price to shipping, while beauty (72%), kitchen accessories (89%), skin-care (94%) and groceries (234%) need bundles or local fulfilment to be viable as single units.

### 5.3 Logistics

- Per-destination tariffs are almost perfectly linear (R² ≈ 1.00): **fixed handling fee + constant per-ounce rate**.
- Pooled across 41 destinations: **slope $8.01/lb ($0.50/oz)**, **intercept $5.48**, R² = 0.72.
- Median rates: **$5.46 at 1 oz**, **$9.34 at 8 oz**, **$12.84 at 16 oz**, **$36.40 at 4.4 lb**.
- Doubling 8 oz → 16 oz costs +37%; but 1 oz → 16 oz costs +135%. Base fee is ~58% of the 8 oz cost, so **multi-item bundles that share one parcel fee** and light/high-value SKUs are the strongest economics.
- Zone differences: Canada (Zone 1) has a high entry fee ($6.64) but the flattest slope ($4.80/lb); Zones 3–4 have low 1 oz entry ($3.75–$3.94) but steep slopes ($12.8–$13.0/lb), punishing heavy parcels.

### 5.4 Seasonality

- **November revenue is 2.76× February** (seasonal index 183 vs 66); Sep–Nov all index above 120.
- Orders concentrate **Monday–Friday, 10:00–14:00**; Thursday is the strongest day; Saturday is almost closed (B2B wholesale pattern).
- Action: build inventory and launch campaigns by late August; plan clearance and product testing for Jan–Feb and April.

---

## 6. Run the project

**Requirements:** Python 3.10+ (tested with Python 3.13).

```powershell
# from the project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. download / snapshot raw sources (UCI workbook ~45 MB)
python src/collect_data.py
# 2. clean and aggregate
python src/preprocess.py
# 3. build country panel, scores and priority ranking
python src/analyze.py
# 4. tests
python -m pytest -q
# 5. rebuild the PDF report (requires Microsoft Edge on Windows)
python src/build_report_pdf.py
# 6. dashboard
streamlit run app.py
```

If `streamlit` fails with `typing_extensions sentinel` or `anyio` errors on Windows, clear a polluted global `PYTHONPATH` in that shell first:

```powershell
$env:PYTHONPATH = $null
streamlit run app.py
```

The dashboard reads `data/processed/` and opens at `http://localhost:8501`.

---

## 7. Project structure

```
cross-border-ecommerce-intelligence/
├── app.py                         # 6-tab Streamlit dashboard
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml                # teal / navy theme
├── src/
│   ├── collect_data.py            # 5 public sources
│   ├── preprocess.py              # cleaning, categories, aggregates
│   ├── analyze.py                 # country panel + scoring
│   └── build_report_pdf.py        # Markdown report → styled PDF (Edge + PyMuPDF)
├── tests/
│   ├── test_pipeline_data.py      # 9 data-validation tests
│   └── test_dashboard.py          # 2 Streamlit smoke/interaction tests
├── data/
│   ├── raw/                       # snapshots (git-ignored)
│   └── processed/                 # analysis-ready CSV/JSON (committed)
├── reports/
│   ├── insight_report.md          # written business report (source)
│   ├── insight_report.html        # print-ready report with SVG charts
│   └── Cross-Border_E-commerce_Insight_Report.pdf  # final PDF report
```

---

## 8. Dashboard tabs

1. **Overview** — KPIs, top-12 priority markets, final recommendation, category revenue, seasonality, pipeline flow.
2. **Market Opportunity** — region/income/ePacket filters, opportunity map, radar profile, 40-market priority table, full 150-economy ranking.
3. **Products & Pricing** — category momentum, revenue share vs growth, like-for-like price index, category selector, shipping affordability by catalogue category.
4. **Logistics & Shipping** — ePacket rate curves for selected destinations, zone tariff scatter, shipping burden by category.
5. **Seasonality** — monthly revenue by year, calendar index, weekday × hour heatmap, category seasonal heatmap.
6. **Data Quality** — cleaning funnel, step table, source lineage and documented limitations.

---

## 9. Limitations

- Online Retail II is a **UK giftware wholesaler (2009–2011)**, not a Chinese exporter; it is a real demand/seasonality proxy, not direct market-size evidence. Currency is GBP and prices include wholesale quantity discounts.
- DummyJSON is a demo catalogue with USD prices and an undocumented `weight` field; used only for price bands and shipping-share scenarios.
- ePacket rates are **US-origin** fulfilment rates, a consistent benchmark rather than China-origin quotes.
- World Bank indicators use the latest year available (mostly 2024–2025; LPI 2022); 150 of 217 economies have complete data.
- Scores are relative percentile indices and should be refreshed with newer data before investment decisions.

---

## 10. Credits

- Dataset: [Online Retail II, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- Macro data: [World Bank Open Data](https://data.worldbank.org/)
- Shipping rate card: [eFulfillment Service 2025 ePacket rates](https://www.efulfillmentservice.com/team-resources/2025-standard-plus/2025-standard-plus-shipping-rates/2025-standard-plus-epost-global-epacket-rates/)
- Product catalogue: [DummyJSON](https://dummyjson.com/products)
- FX snapshot: [open.er-api.com](https://open.er-api.com/v6/latest/USD)