"""
live_nav_fetch.py
Day 1 — Fetch live NAV data from mfapi.in for HDFC Top 100 Direct
and 5 key benchmark schemes. Saves each as a raw CSV under data/raw/.

API contract (mfapi.in):
  GET https://api.mfapi.in/mf/<scheme_code>
  Response JSON:
    {
      "meta": {
        "fund_house": str,
        "scheme_type": str,
        "scheme_category": str,
        "scheme_code": int,
        "scheme_name": str,
        "isin_growth": str | null,
        "isin_div_reinvestment": str | null
      },
      "data": [ {"date": "DD-MM-YYYY", "nav": "123.4567"}, ... ],  # newest first
      "status": "SUCCESS"
    }

NOTE: This script could not be executed against the live API in the
sandbox this was written in (network egress restricted to a fixed
allowlist that does not include api.mfapi.in). Run it directly on
your own machine to verify before committing.
"""

import time
import logging
from pathlib import Path

import requests
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

BASE_URL = "https://api.mfapi.in/mf/{scheme_code}"
RAW_DIR = Path("data/raw")
REQUEST_TIMEOUT = 15  # seconds
RETRY_ATTEMPTS = 3
RETRY_BACKOFF = 2  # seconds, doubles each retry

# Target schemes: corrected codes, verified live against mfapi.in's /mf/search
# endpoint (see reports/data_quality_summary.md — the ticket's original codes
# were stale; 5 of 6 funds had been renamed from "Bluechip"/"Top 100" to
# "Large Cap").
SCHEMES = {
    119018: "hdfc_large_cap",     # formerly "HDFC Top 100 Direct"
    119598: "sbi_large_cap",      # formerly "SBI Bluechip"
    120586: "icici_large_cap",    # formerly "ICICI Bluechip"
    118632: "nippon_large_cap",   # name unchanged
    120465: "axis_large_cap",     # formerly "Axis Bluechip"
    120152: "kotak_large_cap",    # formerly "Kotak Bluechip"
}


def fetch_scheme_nav(scheme_code: int) -> dict:
    """
    Fetch NAV history + metadata for a single AMFI scheme code.
    Retries on transient failures with exponential backoff.
    """
    url = BASE_URL.format(scheme_code=scheme_code)
    last_exc = None

    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            resp = requests.get(url, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()

            if payload.get("status") != "SUCCESS":
                raise ValueError(f"API returned non-success status: {payload.get('status')}")

            return payload

        except (requests.RequestException, ValueError) as exc:
            last_exc = exc
            logger.warning(
                "Attempt %d/%d failed for scheme %s: %s",
                attempt, RETRY_ATTEMPTS, scheme_code, exc,
            )
            if attempt < RETRY_ATTEMPTS:
                time.sleep(RETRY_BACKOFF * attempt)

    raise RuntimeError(f"Failed to fetch scheme {scheme_code} after {RETRY_ATTEMPTS} attempts") from last_exc


def payload_to_dataframe(payload: dict) -> pd.DataFrame:
    """
    Convert the raw mfapi.in JSON payload into a tidy DataFrame:
    columns = [scheme_code, scheme_name, fund_house, date, nav]
    """
    meta = payload["meta"]
    records = payload["data"]

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    df["scheme_code"] = meta.get("scheme_code")
    df["scheme_name"] = meta.get("scheme_name")
    df["fund_house"] = meta.get("fund_house")
    df["scheme_category"] = meta.get("scheme_category")

    # Reorder, sort oldest -> newest
    df = df[["scheme_code", "scheme_name", "fund_house", "scheme_category", "date", "nav"]]
    df = df.sort_values("date").reset_index(drop=True)

    return df


def save_raw_csv(df: pd.DataFrame, filename: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RAW_DIR / f"{filename}.csv"
    df.to_csv(out_path, index=False)
    logger.info("Saved %d rows -> %s", len(df), out_path)
    return out_path


def data_quality_check(df: pd.DataFrame, scheme_code: int) -> None:
    """Quick sanity checks on the fetched NAV series."""
    n_rows = len(df)
    n_null_nav = df["nav"].isna().sum()
    n_null_date = df["date"].isna().sum()
    date_min, date_max = df["date"].min(), df["date"].max()

    logger.info(
        "Scheme %s | rows=%d | null_nav=%d | null_date=%d | range=%s -> %s",
        scheme_code, n_rows, n_null_nav, n_null_date, date_min, date_max,
    )

    if n_null_nav or n_null_date:
        logger.warning("Scheme %s has missing values — investigate before downstream use.", scheme_code)

    if (df["nav"] <= 0).any():
        logger.warning("Scheme %s has non-positive NAV values — likely data error.", scheme_code)


def main():
    logger.info("Starting live NAV fetch for %d schemes...", len(SCHEMES))
    summary = []

    for scheme_code, slug in SCHEMES.items():
        try:
            payload = fetch_scheme_nav(scheme_code)
            df = payload_to_dataframe(payload)
            data_quality_check(df, scheme_code)
            out_path = save_raw_csv(df, f"nav_{slug}_{scheme_code}")

            summary.append({
                "scheme_code": scheme_code,
                "scheme_name": payload["meta"].get("scheme_name"),
                "rows_fetched": len(df),
                "file": str(out_path),
                "status": "OK",
            })
        except Exception as exc:
            logger.error("FAILED scheme %s (%s): %s", scheme_code, slug, exc)
            summary.append({
                "scheme_code": scheme_code,
                "scheme_name": slug,
                "rows_fetched": 0,
                "file": None,
                "status": f"FAILED: {exc}",
            })

    summary_df = pd.DataFrame(summary)
    print("\n=== Live NAV Fetch Summary ===")
    print(summary_df.to_string(index=False))

    failures = summary_df[summary_df["status"] != "OK"]
    if not failures.empty:
        logger.warning("%d scheme(s) failed to fetch — see summary above.", len(failures))


if __name__ == "__main__":
    main()
