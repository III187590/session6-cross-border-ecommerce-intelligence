"""Collect raw data from public sources for the cross-border e-commerce project.

Sources
-------
1. World Bank Open Data API  - macro, digital and logistics indicators by country.
2. open.er-api.com          - live USD exchange rates for 160+ currencies.
3. DummyJSON Products API    - public product catalogue with categories and prices (USD).
4. eFulfillment Service      - 2025 ePacket international shipping rate card (USD, weight tiers).
5. UCI Machine Learning Repo - Online Retail II transaction dataset (2009-2011, Excel).

Run from the project root:
    python src/collect_data.py
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (data-engineering-course-project)"}
TIMEOUT = 60

WORLD_BANK_INDICATORS = {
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

SOURCES = {
    "world_bank": "https://api.worldbank.org/v2/",
    "exchange_rates": "https://open.er-api.com/v6/latest/USD",
    "dummyjson": "https://dummyjson.com/products?limit=0",
    "epacket_rates": (
        "https://www.efulfillmentservice.com/team-resources/2025-standard-plus/"
        "2025-standard-plus-shipping-rates/2025-standard-plus-epost-global-epacket-rates/"
    ),
    "online_retail_ii": "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip",
}


def fetch_json(url: str):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def save_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_world_bank(metadata: dict) -> None:
    print("[1/5] World Bank indicators ...")
    countries = fetch_json(
        "https://api.worldbank.org/v2/country?format=json&per_page=400"
    )
    save_json(RAW / "world_bank_countries.json", countries)
    metadata["world_bank_countries"] = {
        "url": "https://api.worldbank.org/v2/country?format=json&per_page=400",
        "records": len(countries[1]),
    }

    for code in WORLD_BANK_INDICATORS:
        url = (
            f"https://api.worldbank.org/v2/country/all/indicator/{code}"
            f"?format=json&per_page=20000&date=2018:2025"
        )
        payload = fetch_json(url)
        if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
            raise RuntimeError(f"Unexpected World Bank response for {code}")
        save_json(RAW / f"world_bank_{code}.json", payload)
        print(f"    {code}: {len(payload[1])} observations")
        metadata[f"world_bank_{code}"] = {"url": url, "observations": len(payload[1])}


def collect_exchange_rates(metadata: dict) -> None:
    print("[2/5] Live exchange rates (open.er-api.com) ...")
    url = "https://open.er-api.com/v6/latest/USD"
    payload = fetch_json(url)
    if payload.get("result") != "success":
        raise RuntimeError("Exchange rate API did not return success")
    save_json(RAW / "exchange_rates_usd.json", payload)
    print(f"    {len(payload['rates'])} currencies, updated {payload.get('time_last_update_utc')}")
    metadata["exchange_rates"] = {
        "url": url,
        "base": "USD",
        "currencies": len(payload["rates"]),
        "time_last_update_utc": payload.get("time_last_update_utc"),
    }


def collect_dummyjson(metadata: dict) -> None:
    print("[3/5] DummyJSON product catalogue ...")
    payload = fetch_json(SOURCES["dummyjson"])
    save_json(RAW / "dummyjson_products.json", payload)
    print(f"    {len(payload.get('products', []))} products")
    metadata["dummyjson"] = {
        "url": SOURCES["dummyjson"],
        "records": len(payload.get("products", [])),
        "snapshot": payload.get("skip", 0),
    }


def collect_epacket_rates(metadata: dict) -> None:
    print("[4/5] ePacket international shipping rate card ...")
    response = requests.get(SOURCES["epacket_rates"], headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    html_path = RAW / "epacket_rates.html"
    html_path.write_text(response.text, encoding="utf-8")
    tables = pd.read_html(io.StringIO(response.text))
    if not tables:
        raise RuntimeError("No rate table found in ePacket page")
    table = tables[0]
    table.to_csv(RAW / "epacket_rates_table.csv", index=False)
    print(f"    table shape: {table.shape[0]} weight tiers x {table.shape[1]} columns")
    metadata["epacket_rates"] = {
        "url": SOURCES["epacket_rates"],
        "weights_oz": int(table.shape[0]),
        "rate_columns": int(table.shape[1] - 2),
    }


def collect_online_retail(metadata: dict) -> None:
    print("[5/5] UCI Online Retail II dataset ...")
    target = RAW / "online_retail_II.xlsx"
    zip_path = RAW / "online_retail_ii.zip"
    if not target.exists():
        response = requests.get(SOURCES["online_retail_ii"], headers=HEADERS, timeout=300)
        response.raise_for_status()
        zip_path.write_bytes(response.content)
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(RAW)
    if not target.exists():
        # The archive may extract into a nested folder depending on the release
        matches = list(RAW.rglob("online_retail_II.xlsx"))
        if not matches:
            raise FileNotFoundError("online_retail_II.xlsx not found after extraction")
        target = matches[0]
    print(f"    file: {target.name} ({target.stat().st_size / 1e6:.1f} MB)")
    metadata["online_retail_ii"] = {
        "url": SOURCES["online_retail_ii"],
        "file": str(target.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256_of(target),
        "size_mb": round(target.stat().st_size / 1e6, 2),
    }


def main() -> None:
    metadata = {
        "collected_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "project": "Cross-Border E-commerce Intelligence Platform",
    }
    collect_world_bank(metadata)
    collect_exchange_rates(metadata)
    collect_dummyjson(metadata)
    collect_epacket_rates(metadata)
    collect_online_retail(metadata)
    save_json(RAW / "source_metadata.json", metadata)
    print(f"Done. Raw files saved under {RAW}")


if __name__ == "__main__":
    main()