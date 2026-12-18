"""Clean and integrate raw datasets into analysis-ready tables.

Run from the project root:
    python src/preprocess.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Country code mapping (Online Retail country names -> ISO3)
# ---------------------------------------------------------------------------
RETAIL_COUNTRY_ISO3 = {
    "Australia": "AUS", "Austria": "AUT", "Bahrain": "BHR", "Belgium": "BEL",
    "Bermuda": "BMU", "Brazil": "BRA", "Canada": "CAN", "Cyprus": "CYP",
    "Czech Republic": "CZE", "Denmark": "DNK", "EIRE": "IRL", "Finland": "FIN",
    "France": "FRA", "Germany": "DEU", "Greece": "GRC", "Hong Kong": "HKG",
    "Iceland": "ISL", "Israel": "ISR", "Italy": "ITA", "Japan": "JPN",
    "Korea": "KOR", "Lebanon": "LBN", "Lithuania": "LTU", "Malta": "MLT",
    "Netherlands": "NLD", "Nigeria": "NGA", "Norway": "NOR", "Poland": "POL",
    "Portugal": "PRT", "RSA": "ZAF", "Saudi Arabia": "SAU", "Singapore": "SGP",
    "Spain": "ESP", "Sweden": "SWE", "Switzerland": "CHE", "Thailand": "THA",
    "USA": "USA", "United Arab Emirates": "ARE", "United Kingdom": "GBR",
}

EPACKET_COUNTRY_ISO3 = {
    "Canada": "CAN", "Georgia, Republic of": "GEO", "Malta": "MLT",
    "Romania": "ROU", "Slovak Republic (Slovakia)": "SVK", "Turkey": "TUR",
    "Cyprus": "CYP", "Indonesia": "IDN", "Lebanon": "LBN", "Hungary": "HUN",
    "Gibraltar": "GIB", "Iceland": "ISL", "Lithuania": "LTU", "Poland": "POL",
    "Portugal": "PRT", "Croatia": "HRV", "Greece": "GRC", "Israel": "ISR",
    "Luxembourg": "LUX", "Sweden": "SWE", "Belgium": "BEL", "Denmark": "DNK",
    "Estonia": "EST", "Finland": "FIN", "Ireland": "IRL", "Italy": "ITA",
    "Netherlands": "NLD", "Switzerland": "CHE", "India": "IND",
    "Malaysia": "MYS", "Singapore": "SGP", "Thailand": "THA",
    "Australia": "AUS", "New Zealand": "NZL", "Brazil": "BRA", "France": "FRA",
    "Germany": "DEU", "Japan": "JPN", "Hong Kong": "HKG",
    "Korea, Republic of (South Korea)": "KOR",
    "United Kingdom of Great Britain and Northern Ireland": "GBR",
}

# Ordered keyword rules for product categories. First matching rule wins.
CATEGORY_RULES = [
    ("Cards & Stationery",
     r"CARD|WRAP|RIBBON|PAPER|STICKER|ENVELOPE|NOTEBOOK|\bPEN\b|PENCIL|PARTY|BANNER|"
     r"BALLOON|CHALK|DRAWING|\bTAPE\b|BIRTHDAY|GIFT TAG|MEMO BOARD|MEMOBOARD|\bTAG\b"),
    ("Christmas & Seasonal",
     r"CHRISTMAS|XMAS|SANTA|REINDEER|SNOWFLAKE|ADVENT|HALLOWEEN|EASTER|VALENTINE"),
    ("Lighting", r"LIGHT|LAMP|LANTERN|CANDLE"),
    ("Kitchen & Dining",
     r"MUG|\bCUP\b|PLATE|BOWL|TEAPOT|CUTLERY|\bJAR\b|BOTTLE|BAKING|COOKWARE|KITCHEN|TEA|"
     r"COFFEE|CAKE|\bTIN\b|LUNCH|EGG|MILK|JUG|TRAY|SERVING|CORKSCREW|GRATER|WHISK|SPOON|"
     r"\bFORK\b|SUGAR|PANTRY|COOKER|FRYING|CASSEROLE|OVEN|PESTLE|MORTAR|COLANDER|SIEVE|"
     r"ROLLING PIN|JAM MAKING|BREAD BIN"),
    ("Bags & Accessories",
     r"\bBAG\b|PURSE|WALLET|LUGGAGE|UMBRELLA|SCARF|\bBELT\b|GLOVE|\bHAT\b|SHOE|BACKPACK|"
     r"TOTE|POUCH|SHOPPER|SATCHEL|HAND WARMER|SILK FAN"),
    ("Toys & Games",
     r"TOY|GAME|PUZZLE|DOLL|PLAYHOUSE|SKITTLES|TEDDY|KIDS|CHILDREN|WOODEN|BALL|DOMINO|"
     r"CHESS|BINGO|MAGNET|JIGSAW|RATTLE|KALEIDOSCOPE|YOYO|BUILDING BLOCK|PAINT SET|CLAY|GLIDER"),
    ("Jewellery & Wearables",
     r"NECKLACE|BRACELET|EARRING|\bRING\b|BROOCH|JEWEL|HAIR|\bCLIP\b|WATCH|TIARA|BEAD|CHARM|PENDANT"),
    ("Home Decor",
     r"HEART|FRAME|CLOCK|MIRROR|\bSIGN\b|VASE|DECORATION|ORNAMENT|BUNTING|CUSHION|CURTAIN|"
     r"DOORSTOP|\bHOOK\b|WALL|PHOTO|PLACEMAT|RUG|\bMAT\b|THROW|TOWEL|HOLDER|MONEY BANK|PIGGY|"
     r"WICKER|STORAGE|\bBOX\b|DOORMAT|CABINET|DRAWER|SHELF|BLACK BOARD|CHALKBOARD"),
    ("Garden & Outdoor",
     r"GARDEN|FLOWER|PLANT|\bBIRD\b|WATERING|SEED|\bPOT\b|PLANTER|OUTDOOR|PARASOL|WINDMILL|"
     r"FEEDER|GNOME|FAIRY"),
]

NON_PRODUCT_DESC = re.compile(
    r"^ADJUSTMENT|^ADJUST |BANK CHARGE|AMAZON FEE|^MANUAL$|^DISCOUNT|^SAMPLES$|"
    r"POSTAGE|DOTCOM|CRUK|COMMISSION",
    re.IGNORECASE,
)


def save_csv(df: pd.DataFrame, name: str, index: bool = False) -> None:
    df.to_csv(PROCESSED / name, index=index, encoding="utf-8")
    print(f"    wrote {name} ({len(df):,} rows)")


def categorize_description(description: str) -> str:
    text = str(description).upper()
    for category, pattern in CATEGORY_RULES:
        if re.search(pattern, text):
            return category
    return "Other Gift & Everyday"


# ---------------------------------------------------------------------------
# 1. Online Retail II
# ---------------------------------------------------------------------------
def clean_retail(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    stats: dict = {"raw_rows": int(len(raw))}
    raw_profile = {
        "raw_missing_description_rows": int(raw["Description"].isna().sum()),
        "raw_missing_customer_id_rows": int(raw["Customer ID"].isna().sum()),
        "raw_cancellation_invoices": int(raw["Invoice"].astype(str).str.upper().str.startswith("C").sum()),
        "raw_nonpositive_quantity_rows": int((raw["Quantity"] <= 0).sum()),
        "raw_nonpositive_price_rows": int((raw["Price"] <= 0).sum()),
        "raw_duplicate_rows": int(raw.duplicated().sum()),
        "raw_sheets": 2,
        "raw_countries": int(raw["Country"].nunique()),
        "raw_unique_stockcodes": int(raw["StockCode"].astype(str).nunique()),
    }
    stats["raw_profile"] = raw_profile
    df = raw.copy()
    df["Invoice"] = df["Invoice"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.upper().str.strip()

    duplicated = int(df.duplicated().sum())
    stats["duplicate_rows_removed"] = duplicated
    df = df.drop_duplicates()

    mask_steps = {
        "cancellation_rows_removed": lambda x: x["Invoice"].str.upper().str.startswith("C"),
        "nonpositive_quantity_rows_removed": lambda x: x["Quantity"] <= 0,
        "nonpositive_price_rows_removed": lambda x: x["Price"] <= 0,
        "missing_description_rows_removed": lambda x: x["Description"].isna(),
    }
    for key, mask_fn in mask_steps.items():
        mask = mask_fn(df)
        stats[key] = int(mask.sum())
        df = df.loc[~mask].copy()

    stats["missing_customer_id_rows_retained"] = int(df["Customer ID"].isna().sum())
    df["Customer ID"] = df["Customer ID"].fillna(-1).astype("int64")
    df["customer_key"] = df["Customer ID"].where(df["Customer ID"] > 0)

    df["Description"] = df["Description"].astype(str).str.upper().str.strip()
    non_product_stock = ~df["StockCode"].str.contains(r"\d", regex=True)
    non_product_desc = df["Description"].str.contains(NON_PRODUCT_DESC, regex=True, na=False)
    non_product = non_product_stock | non_product_desc
    stats["non_product_rows_removed"] = int(non_product.sum())
    df = df[~non_product].copy()

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["revenue_gbp"] = df["Quantity"] * df["Price"]
    df["category"] = df["Description"].map(categorize_description)
    df["ym"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["year"] = df["InvoiceDate"].dt.year
    df["month"] = df["InvoiceDate"].dt.month
    df["weekday_num"] = df["InvoiceDate"].dt.day_of_week
    df["hour"] = df["InvoiceDate"].dt.hour

    outlier = ((df["Quantity"] > 10000) | (df["Price"] > 500))
    df["is_extreme_outlier"] = outlier

    # 2011-12 is a partial month (data ends 9 Dec 2011) -> excluded from analysis
    partial = df["ym"] == "2011-12"
    stats["partial_final_month_rows_excluded"] = int(partial.sum())
    outlier_in_scope = outlier & ~partial
    stats["extreme_outlier_rows_excluded"] = int(outlier_in_scope.sum())
    stats["extreme_outlier_revenue_excluded_gbp"] = round(
        float(df.loc[outlier_in_scope, "revenue_gbp"].sum()), 2
    )
    clean = df[~partial & ~outlier_in_scope].copy()
    stats["analysis_rows"] = int(len(clean))
    stats["analysis_revenue_gbp"] = round(float(clean["revenue_gbp"].sum()), 2)
    stats["analysis_period"] = f"{clean['ym'].min()} to {clean['ym'].max()}"
    stats["analysis_customers_known"] = int(clean["customer_key"].nunique())
    stats["analysis_countries"] = int(clean["Country"].nunique())
    stats["total_rows_accounted"] = int(
        stats["duplicate_rows_removed"] + sum(stats[k] for k in mask_steps)
        + stats["non_product_rows_removed"] + stats["extreme_outlier_rows_excluded"]
        + stats["partial_final_month_rows_excluded"] + stats["analysis_rows"]
    )
    return clean, stats


def build_retail_tables(df: pd.DataFrame) -> None:
    print("[retail] building retail aggregates ...")
    uk = df[df["Country"] == "United Kingdom"]
    non_uk = df[df["Country"] != "United Kingdom"]
    export_revenue = non_uk["revenue_gbp"].sum()

    # Monthly sales trend
    monthly = (
        df.groupby("ym")
        .agg(
            orders=("Invoice", "nunique"),
            line_items=("Quantity", "size"),
            units=("Quantity", "sum"),
            revenue_gbp=("revenue_gbp", "sum"),
            active_customers=("customer_key", "nunique"),
            countries=("Country", "nunique"),
        )
        .reset_index()
    )
    monthly["year"] = monthly["ym"].str[:4].astype(int)
    monthly["month"] = monthly["ym"].str[5:7].astype(int)
    monthly["avg_order_value_gbp"] = (monthly["revenue_gbp"] / monthly["orders"]).round(2)
    save_csv(monthly, "retail_monthly.csv")

    # Calendar-month seasonality index (average across years present for each month)
    monthly["year_month_mean"] = monthly.groupby("year")["revenue_gbp"].transform("mean")
    seasonal = (
        monthly.groupby("month")
        .agg(avg_monthly_revenue_gbp=("revenue_gbp", "mean"), years_observed=("year", "nunique"))
        .reset_index()
    )
    seasonal["seasonal_index"] = (
        seasonal["avg_monthly_revenue_gbp"] / seasonal["avg_monthly_revenue_gbp"].mean() * 100
    ).round(1)
    seasonal["month_name"] = seasonal["month"].map(lambda m: pd.Timestamp(2020, int(m), 1).strftime("%b"))
    save_csv(seasonal, "retail_monthly_seasonality.csv")

    # Weekday x hour heatmap
    weekday_hour = (
        df.groupby(["weekday_num", "hour"])
        .agg(revenue_gbp=("revenue_gbp", "sum"), orders=("Invoice", "nunique"), line_items=("Quantity", "size"))
        .reset_index()
    )
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday_hour["weekday"] = weekday_hour["weekday_num"].map(lambda d: day_names[int(d)])
    save_csv(weekday_hour, "retail_weekday_hour.csv")

    # Category summary with YoY growth (Jan-Nov comparable period)
    def period_rev(frame: pd.DataFrame, mask_year: int) -> pd.Series:
        sub = frame[(frame["year"] == mask_year) & (frame["month"] <= 11)]
        return sub.groupby("category")["revenue_gbp"].sum()

    yoy_cat = pd.DataFrame({
        "rev_2010": period_rev(df, 2010),
        "rev_2011": period_rev(df, 2011),
    }).fillna(0)
    yoy_cat["yoy_growth_pct"] = np.where(
        yoy_cat["rev_2010"] > 0,
        (yoy_cat["rev_2011"] / yoy_cat["rev_2010"] - 1) * 100,
        np.nan,
    )

    cat_top_country = (
        df.groupby(["category", "Country"])["revenue_gbp"].sum().reset_index()
        .sort_values("revenue_gbp", ascending=False)
        .drop_duplicates("category")
        .set_index("category")
    )
    cat = (
        df.groupby("category")
        .agg(
            line_items=("Quantity", "size"),
            orders=("Invoice", "nunique"),
            units=("Quantity", "sum"),
            revenue_gbp=("revenue_gbp", "sum"),
            median_unit_price_gbp=("Price", "median"),
            avg_unit_price_gbp=("Price", "mean"),
            unique_products=("StockCode", "nunique"),
            countries_sold=("Country", "nunique"),
        )
        .reset_index()
    )
    cat["revenue_share_pct"] = (cat["revenue_gbp"] / df["revenue_gbp"].sum() * 100).round(2)
    cat["avg_unit_price_gbp"] = (cat["revenue_gbp"] / cat["units"]).round(2)
    cat["top_country"] = cat["category"].map(cat_top_country["Country"])
    cat["top_country_share_pct"] = (
        cat["category"].map(cat_top_country["revenue_gbp"]) / cat["revenue_gbp"] * 100
    ).round(1)
    cat["yoy_growth_pct"] = cat["category"].map(yoy_cat["yoy_growth_pct"]).round(1)
    cat = cat.sort_values("revenue_gbp", ascending=False)
    save_csv(cat, "retail_category_summary.csv")

    # Category x month seasonal index
    cm = df.groupby(["category", "ym"]).agg(revenue_gbp=("revenue_gbp", "sum")).reset_index()
    cm["month"] = cm["ym"].str[5:7].astype(int)
    cm = cm.groupby(["category", "month"])["revenue_gbp"].mean().reset_index()
    cm["seasonal_index"] = (
        cm["revenue_gbp"] / cm.groupby("category")["revenue_gbp"].transform("mean") * 100
    ).round(1)
    save_csv(cm, "retail_category_month.csv")

    # Country summary
    top_cat_by_country = (
        df.groupby(["Country", "category"])["revenue_gbp"].sum().reset_index()
        .sort_values("revenue_gbp", ascending=False)
        .drop_duplicates("Country")
        .set_index("Country")
    )
    country = (
        df.groupby("Country")
        .agg(
            line_items=("Quantity", "size"),
            orders=("Invoice", "nunique"),
            units=("Quantity", "sum"),
            revenue_gbp=("revenue_gbp", "sum"),
            customers=("customer_key", "nunique"),
            median_unit_price_gbp=("Price", "median"),
            active_months=("ym", "nunique"),
        )
        .reset_index()
    )
    country["iso3"] = country["Country"].map(RETAIL_COUNTRY_ISO3)
    country["revenue_share_pct"] = (country["revenue_gbp"] / df["revenue_gbp"].sum() * 100).round(3)
    country["export_revenue_share_pct"] = np.where(
        country["Country"] != "United Kingdom",
        country["revenue_gbp"] / export_revenue * 100,
        np.nan,
    ).round(2)
    country["avg_order_value_gbp"] = (country["revenue_gbp"] / country["orders"]).round(2)
    country["top_category"] = country["Country"].map(top_cat_by_country["category"])
    country["top_category_share_pct"] = (
        country["Country"].map(top_cat_by_country["revenue_gbp"]) / country["revenue_gbp"] * 100
    ).round(1)

    # YoY by country Jan-Nov
    def period_rev_country(mask_year: int) -> pd.Series:
        sub = df[(df["year"] == mask_year) & (df["month"] <= 11)]
        return sub.groupby("Country")["revenue_gbp"].sum()

    yoy_country = pd.DataFrame({"rev_2010": period_rev_country(2010), "rev_2011": period_rev_country(2011)})
    yoy_country["yoy_growth_pct"] = np.where(
        yoy_country["rev_2010"] > 0,
        (yoy_country["rev_2011"] / yoy_country["rev_2010"] - 1) * 100,
        np.nan,
    )
    country["yoy_growth_pct"] = country["Country"].map(yoy_country["yoy_growth_pct"]).round(1)

    # Like-for-like price index vs UK within categories (weighted by country's category mix)
    cat_country_prices = (
        df.groupby(["Country", "category"])["Price"].agg(["median", "size"]).reset_index()
    )
    uk_prices = (
        cat_country_prices[cat_country_prices["Country"] == "United Kingdom"]
        .set_index("category")["median"].rename("uk_median_price")
    )
    cat_country_prices = cat_country_prices.merge(uk_prices, on="category", how="left")
    cat_country_prices["price_ratio"] = cat_country_prices["median"] / cat_country_prices["uk_median_price"]
    weights = df.groupby(["Country", "category"])["revenue_gbp"].sum().rename("weight").reset_index()
    cat_country_prices = cat_country_prices.merge(weights, on=["Country", "category"], how="left")
    cat_country_prices = cat_country_prices[cat_country_prices["Country"] != "United Kingdom"]
    cat_country_prices["w_price_ratio"] = cat_country_prices["price_ratio"] * cat_country_prices["weight"]

    def weighted_price_index(group: pd.DataFrame) -> float:
        valid = group.dropna(subset=["price_ratio"])
        if valid.empty or valid["weight"].sum() == 0:
            return float("nan")
        return float(valid["w_price_ratio"].sum() / valid["weight"].sum() * 100)

    price_index = (
        cat_country_prices.groupby("Country").apply(weighted_price_index, include_groups=False)
        .rename("like_for_like_price_index_vs_uk")
    )
    country["like_for_like_price_index_vs_uk"] = country["Country"].map(price_index).round(1)
    country = country.sort_values("revenue_gbp", ascending=False)
    save_csv(country, "retail_country_summary.csv")

    # Top products
    top_country_product = (
        df.groupby(["StockCode", "Country"])["revenue_gbp"].sum().reset_index()
        .sort_values("revenue_gbp", ascending=False)
        .drop_duplicates("StockCode")
        .set_index("StockCode")
    )
    products = (
        df.groupby("StockCode")
        .agg(
            description=("Description", "first"),
            category=("category", "first"),
            orders=("Invoice", "nunique"),
            units=("Quantity", "sum"),
            revenue_gbp=("revenue_gbp", "sum"),
            median_unit_price_gbp=("Price", "median"),
            countries_sold=("Country", "nunique"),
        )
        .reset_index()
    )
    products["revenue_share_pct"] = (products["revenue_gbp"] / df["revenue_gbp"].sum() * 100).round(3)
    products["top_country"] = products["StockCode"].map(top_country_product["Country"])
    products = products.sort_values("revenue_gbp", ascending=False).head(100)
    save_csv(products, "retail_top_products.csv")

    # Top export markets for non-UK sales
    export_country = country[country["Country"] != "United Kingdom"].sort_values("revenue_gbp", ascending=False)
    save_csv(export_country.head(25), "retail_export_markets.csv")

    # Price by category x market (top markets + UK, enough observations)
    top_markets = list(country["Country"].head(14))
    if "United Kingdom" not in top_markets:
        top_markets.append("United Kingdom")
    pcm = (
        df[df["Country"].isin(top_markets)]
        .groupby(["Country", "category"])
        .agg(
            line_items=("Quantity", "size"),
            orders=("Invoice", "nunique"),
            median_unit_price_gbp=("Price", "median"),
            p25_unit_price_gbp=("Price", lambda s: s.quantile(0.25)),
            p75_unit_price_gbp=("Price", lambda s: s.quantile(0.75)),
            revenue_gbp=("revenue_gbp", "sum"),
        )
        .reset_index()
    )
    pcm = pcm[pcm["line_items"] >= 40]
    pcm = pcm.merge(uk_prices, on="category", how="left")
    pcm["price_index_vs_uk"] = (pcm["median_unit_price_gbp"] / pcm["uk_median_price"] * 100).round(1)
    pcm["iso3"] = pcm["Country"].map(RETAIL_COUNTRY_ISO3)
    save_csv(pcm, "retail_price_by_category_market.csv")

    # Small reproducible sample for inspection/tests
    save_csv(df.sample(500, random_state=42).sort_values("InvoiceDate"), "retail_clean_sample.csv")


# ---------------------------------------------------------------------------
# 2. DummyJSON product catalogue
# ---------------------------------------------------------------------------
def build_catalog() -> pd.DataFrame:
    print("[catalog] building DummyJSON product tables ...")
    payload = json.loads((RAW / "dummyjson_products.json").read_text(encoding="utf-8"))
    products = pd.DataFrame(payload["products"])
    catalog = pd.DataFrame({
        "product_id": products["id"],
        "title": products["title"],
        "category": products["category"],
        "price_usd": products["price"].astype(float),
        "discount_pct": products["discountPercentage"].astype(float),
        "rating": products["rating"].astype(float),
        "stock": products["stock"].astype(int),
        "brand": products.get("brand").fillna("Unbranded"),
        "sku": products["sku"],
        "availability_status": products.get("availabilityStatus", "Unknown"),
        "min_order_qty": products.get("minimumOrderQuantity", 1),
        "weight_field_raw": products.get("weight"),
    })
    save_csv(catalog, "catalog_products.csv")

    summary = (
        catalog.groupby("category")
        .agg(
            products=("product_id", "count"),
            median_price_usd=("price_usd", "median"),
            p25_price_usd=("price_usd", lambda s: s.quantile(0.25)),
            p75_price_usd=("price_usd", lambda s: s.quantile(0.75)),
            min_price_usd=("price_usd", "min"),
            max_price_usd=("price_usd", "max"),
            mean_rating=("rating", "mean"),
            mean_discount_pct=("discount_pct", "mean"),
            total_stock=("stock", "sum"),
        )
        .reset_index()
        .sort_values("median_price_usd", ascending=False)
    )
    for col in ["median_price_usd", "p25_price_usd", "p75_price_usd", "mean_rating", "mean_discount_pct"]:
        summary[col] = summary[col].round(2)
    save_csv(summary, "catalog_category_summary.csv")
    print(f"    {len(catalog)} products across {catalog['category'].nunique()} categories")
    return summary


# ---------------------------------------------------------------------------
# 3. ePacket shipping rate card
# ---------------------------------------------------------------------------
def build_epacket() -> pd.DataFrame:
    print("[shipping] building ePacket rate tables ...")
    raw = pd.read_csv(RAW / "epacket_rates_table.csv")
    raw = raw.rename(columns={"Weight (Oz)": "weight_oz", "Weight (Lbs)": "weight_lb"})
    rate_cols = [c for c in raw.columns if "(Zone" in c]

    tidy = raw.melt(id_vars=["weight_oz", "weight_lb"], value_vars=rate_cols,
                    var_name="rate_column", value_name="rate_raw")
    tidy["zone"] = tidy["rate_column"].str.extract(r"\(Zone (\d+)\)").astype(int)
    tidy["country_label"] = tidy["rate_column"].str.replace(r"\s*\(Zone \d+\)$", "", regex=True)
    tidy["iso3"] = tidy["country_label"].map(EPACKET_COUNTRY_ISO3)
    tidy["rate_usd"] = (
        tidy["rate_raw"].astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False).astype(float)
    )
    missing_map = tidy.loc[tidy["iso3"].isna(), "country_label"].unique().tolist()
    if missing_map:
        print("    WARNING unmapped ePacket countries:", missing_map)
    tidy = tidy[["country_label", "iso3", "zone", "weight_oz", "weight_lb", "rate_usd"]]
    save_csv(tidy, "epacket_rates_tidy.csv")

    # Per-country summary
    rows = []
    for (iso3, label, zone), grp in tidy.groupby(["iso3", "country_label", "zone"]):
        grp = grp.sort_values("weight_oz")
        rate_at = lambda oz: float(grp.loc[(grp["weight_oz"] - oz).abs().idxmin(), "rate_usd"])
        x = grp["weight_lb"].to_numpy()
        y = grp["rate_usd"].to_numpy()
        slope, intercept = np.polyfit(x, y, 1)
        y_hat = slope * x + intercept
        ss_res = float(np.sum((y - y_hat) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
        rows.append({
            "iso3": iso3,
            "country_label": label,
            "zone": zone,
            "rate_1oz_usd": rate_at(1),
            "rate_4oz_usd": rate_at(4),
            "rate_8oz_usd": rate_at(8),
            "rate_16oz_usd": rate_at(16),
            "rate_32oz_usd": rate_at(32),
            "rate_70_4oz_usd": rate_at(70.4),
            "slope_usd_per_lb": round(float(slope), 2),
            "intercept_usd": round(float(intercept), 2),
            "r2": round(float(r2), 4),
            "cost_multiple_70_4_vs_1oz": round(rate_at(70.4) / rate_at(1), 2),
        })
    summary = pd.DataFrame(rows).sort_values(["zone", "rate_8oz_usd"]).reset_index(drop=True)
    save_csv(summary, "epacket_country_summary.csv")

    # Pooled weight elasticity / linear fit
    x = tidy["weight_lb"].to_numpy()
    y = tidy["rate_usd"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    r2 = 1 - float(np.sum((y - y_hat) ** 2) / np.sum((y - y.mean()) ** 2))
    curve = tidy.groupby("weight_oz")["rate_usd"].agg(["median", "mean", "min", "max"]).reset_index()
    curve.columns = ["weight_oz", "median_rate_usd", "mean_rate_usd", "min_rate_usd", "max_rate_usd"]
    curve["weight_lb"] = (curve["weight_oz"] / 16).round(4)
    save_csv(curve, "epacket_weight_curve.csv")
    analysis = {
        "pooled_linear_fit": {
            "slope_usd_per_lb": round(float(slope), 3),
            "slope_usd_per_oz": round(float(slope / 16), 4),
            "intercept_usd": round(float(intercept), 3),
            "r2": round(float(r2), 4),
        },
        "weight_range_oz": [float(tidy["weight_oz"].min()), float(tidy["weight_oz"].max())],
        "destinations": int(tidy["iso3"].nunique()),
        "zones": int(tidy["zone"].nunique()),
        "median_rate_1oz_usd": round(float(curve.loc[curve["weight_oz"] == 1, "median_rate_usd"].iloc[0]), 2),
        "median_rate_8oz_usd": round(float(curve.loc[(curve["weight_oz"] - 8).abs().idxmin(), "median_rate_usd"]), 2),
        "median_rate_16oz_usd": round(float(curve.loc[(curve["weight_oz"] - 16).abs().idxmin(), "median_rate_usd"]), 2),
        "median_rate_70_4oz_usd": round(float(curve.loc[(curve["weight_oz"] - 70.4).abs().idxmin(), "median_rate_usd"]), 2),
    }
    (PROCESSED / "epacket_analysis.json").write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    return summary


def build_shipping_burden(catalog_summary: pd.DataFrame, epacket_summary: pd.DataFrame) -> None:
    """Shipping cost as % of category median price, using ePacket median rate across destinations."""
    print("[shipping] building shipping burden table ...")
    rate_8 = epacket_summary["rate_8oz_usd"].median()
    rate_16 = epacket_summary["rate_16oz_usd"].median()
    rate_4 = epacket_summary["rate_4oz_usd"].median()
    burden = catalog_summary[["category", "products", "median_price_usd", "p25_price_usd", "p75_price_usd"]].copy()
    burden["median_ship_4oz_usd"] = round(rate_4, 2)
    burden["median_ship_8oz_usd"] = round(rate_8, 2)
    burden["median_ship_16oz_usd"] = round(rate_16, 2)
    burden["ship_share_4oz_pct"] = (rate_4 / burden["median_price_usd"] * 100).round(2)
    burden["ship_share_8oz_pct"] = (rate_8 / burden["median_price_usd"] * 100).round(2)
    burden["ship_share_16oz_pct"] = (rate_16 / burden["median_price_usd"] * 100).round(2)
    burden = burden.sort_values("ship_share_8oz_pct")
    save_csv(burden, "catalog_shipping_burden.csv")


def main() -> None:
    print("Loading Online Retail II Excel workbook ...")
    xl = pd.ExcelFile(RAW / "online_retail_II.xlsx")
    frames = [pd.read_excel(xl, sheet_name=s) for s in xl.sheet_names]
    raw_retail = pd.concat(frames, ignore_index=True)
    print(f"    loaded {len(raw_retail):,} rows from {len(frames)} sheets")

    clean, retail_stats = clean_retail(raw_retail)
    print("Cleaning summary:", json.dumps(retail_stats, indent=2))
    build_retail_tables(clean)

    catalog_summary = build_catalog()
    epacket_summary = build_epacket()
    build_shipping_burden(catalog_summary, epacket_summary)

    # Data quality report
    source_meta_path = RAW / "source_metadata.json"
    source_meta = json.loads(source_meta_path.read_text(encoding="utf-8")) if source_meta_path.exists() else {}
    quality = {
        "generated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        "retail_cleaning": retail_stats,
        "sources": source_meta,
        "notes": [
            "Online Retail II is a UK-based online giftware retailer (2009-12 to 2011-12). "
            "2011-12 is a partial month (ends 9 Dec 2011) and is excluded from analysis.",
            "Extreme outliers (Quantity > 10,000 or Price > 500 GBP) are excluded from KPI tables; "
            "see extreme_outlier_rows_excluded.",
            "Rows without Customer ID are retained in sales totals (13% of revenue) but excluded "
            "from customer counts.",
            "DummyJSON 'weight' field ranges 1-10 and has no documented unit, so it is NOT used as "
            "physical weight; shipping burden is shown by parcel weight scenarios (4/8/16 oz).",
            "ePacket rates are 2025 public rates from a US fulfillment provider. They are a proxy for "
            "weight-based international small-parcel pricing, not China Post quotes.",
        ],
    }
    (PROCESSED / "data_quality.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    print("Done. Processed tables saved under", PROCESSED)


if __name__ == "__main__":
    main()