"""
load_nav_json.py
Loads a raw mfapi.in JSON payload (as saved by live_nav_fetch.py, or
downloaded directly) into the MySQL database defined in sql/schema.sql.

Populates:
  - amc_master      (insert fund house if not already present)
  - fund_master     (insert/update the scheme record)
  - nav_history     (bulk insert NAV rows, idempotent on re-run)

Usage:
    python3 load_nav_json.py data/raw/125497.json
"""

import sys
import json
import logging
from pathlib import Path
from datetime import datetime

import pymysql

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

DB_CONFIG = dict(
    host="localhost",
    port=3304,
    user="root",
    password="root",

    database="mf_analytics",

    charset="utf8mb4",
)



def load_payload(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    if payload.get("status") != "SUCCESS":
        raise ValueError(f"Payload status is not SUCCESS: {payload.get('status')}")
    return payload


def get_or_create_amc(cursor, amc_name: str) -> int:
    cursor.execute("SELECT amc_id FROM amc_master WHERE amc_name = %s", (amc_name,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("INSERT INTO amc_master (amc_name) VALUES (%s)", (amc_name,))
    return cursor.lastrowid


def upsert_fund_master(cursor, meta: dict, amc_id: int) -> None:
    sql = """
        INSERT INTO fund_master
            (amfi_code, scheme_name, amc_id, category, sub_category,
             scheme_type, isin_growth, isin_div_reinvestment)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            scheme_name = VALUES(scheme_name),
            amc_id = VALUES(amc_id),
            category = VALUES(category),
            sub_category = VALUES(sub_category),
            scheme_type = VALUES(scheme_type),
            isin_growth = VALUES(isin_growth),
            isin_div_reinvestment = VALUES(isin_div_reinvestment)
    """
    # scheme_category from mfapi.in is like "Equity Scheme - Small Cap Fund"
    # split into category / sub_category where possible
    raw_category = meta.get("scheme_category") or ""
    if "-" in raw_category:
        category, sub_category = [s.strip() for s in raw_category.split("-", 1)]
    else:
        category, sub_category = raw_category.strip() or None, None

    cursor.execute(sql, (
        meta["scheme_code"],
        meta["scheme_name"],
        amc_id,
        category,
        sub_category,
        meta.get("scheme_type"),
        meta.get("isin_growth"),
        meta.get("isin_div_reinvestment"),
    ))


def bulk_insert_nav(cursor, scheme_code: int, records: list) -> tuple[int, int]:
    """Insert NAV rows, skipping duplicates. Returns (inserted, skipped)."""
    sql = """
        INSERT IGNORE INTO nav_history (amfi_code, nav_date, nav_value)
        VALUES (%s, %s, %s)
    """
    rows = []
    skipped_parse = 0
    for rec in records:
        try:
            nav_date = datetime.strptime(rec["date"], "%d-%m-%Y").date()
            nav_value = float(rec["nav"])
            rows.append((scheme_code, nav_date, nav_value))
        except (ValueError, KeyError) as exc:
            skipped_parse += 1
            logger.warning("Skipping malformed record %s: %s", rec, exc)

    cursor.executemany(sql, rows)
    inserted = cursor.rowcount  # note: INSERT IGNORE returns count of actually inserted rows
    return inserted, skipped_parse


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 load_nav_json.py <path_to_json>")
        sys.exit(1)

    path = Path(sys.argv[1])
    payload = load_payload(path)
    meta = payload["meta"]
    records = payload["data"]

    logger.info("Loading scheme %s (%s) - %d NAV records",
                meta["scheme_code"], meta["scheme_name"], len(records))

    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cursor:
            amc_id = get_or_create_amc(cursor, meta["fund_house"])
            upsert_fund_master(cursor, meta, amc_id)
            inserted, skipped = bulk_insert_nav(cursor, meta["scheme_code"], records)
        conn.commit()

        logger.info(
            "Done. amc_id=%s, nav rows inserted=%d, parse_skipped=%d, "
            "duplicates_ignored=%d",
            amc_id, inserted, skipped, len(records) - skipped - inserted,
        )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
