"""
data_ingestion.py
Day 1 — Load all provided CSV datasets, profile them (shape, dtypes,
head, anomalies), explore the fund master, and cross-validate AMFI
scheme codes between fund_master and nav_history.

This script auto-discovers every *.csv in data/raw/, so it will work
regardless of exactly how many files are dropped in there. Files whose
name contains "fund_master" or "nav_history" get extra, targeted
checks (steps 6 & 7 of the Day 1 ticket).

NOTE: Written without access to the actual 10 source CSVs (not provided
at the time this was written), so the AMFI-code-column guesses below
are best-effort. Update FUND_MASTER_CODE_COL / NAV_HISTORY_CODE_COL
once you know the real column names.
"""

import logging
from pathlib import Path

import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

RAW_DIR = Path("data/raw")

# Candidate column names for the AMFI scheme code in each file —
# adjust to match your actual schema once known.
CANDIDATE_CODE_COLS = ["amfi_code", "scheme_code", "amfi_scheme_code", "code"]


def discover_csvs(directory: Path) -> list[Path]:
    files = sorted(directory.glob("*.csv"))
    if not files:
        logger.warning("No CSV files found in %s — nothing to ingest.", directory)
    return files


def load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV with a couple of common-encoding fallbacks."""
    for encoding in ("utf-8", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {path} with utf-8 or latin-1")


def profile_dataframe(name: str, df: pd.DataFrame) -> dict:
    """Print shape/dtypes/head, and return an anomaly summary dict."""
    print(f"\n{'=' * 70}")
    print(f"FILE: {name}")
    print(f"{'=' * 70}")
    print(f"Shape: {df.shape}")
    print("\nDtypes:")
    print(df.dtypes)
    print("\nHead:")
    print(df.head())

    n_dupes = df.duplicated().sum()
    null_counts = df.isna().sum()
    cols_with_nulls = null_counts[null_counts > 0]

    anomalies = []
    if n_dupes > 0:
        anomalies.append(f"{n_dupes} fully duplicated rows")
    if not cols_with_nulls.empty:
        for col, cnt in cols_with_nulls.items():
            pct = 100 * cnt / len(df) if len(df) else 0
            anomalies.append(f"column '{col}' has {cnt} nulls ({pct:.1f}%)")

    # Flag columns that are entirely one value (likely constant/junk)
    for col in df.columns:
        if df[col].nunique(dropna=False) == 1:
            anomalies.append(f"column '{col}' has a single constant value")

    if anomalies:
        print("\nAnomalies detected:")
        for a in anomalies:
            print(f"  - {a}")
    else:
        print("\nNo anomalies detected.")

    return {
        "file": name,
        "rows": df.shape[0],
        "cols": df.shape[1],
        "duplicates": int(n_dupes),
        "null_columns": list(cols_with_nulls.index),
        "anomalies": anomalies,
    }


def find_code_column(df: pd.DataFrame) -> str | None:
    for col in CANDIDATE_CODE_COLS:
        if col in df.columns:
            return col
    # fall back: any column literally named with 'code' in it
    for col in df.columns:
        if "code" in col.lower():
            return col
    return None


def explore_fund_master(df: pd.DataFrame) -> None:
    """Step 6: print unique fund houses, categories, sub-categories, risk grades."""
    print(f"\n{'=' * 70}")
    print("FUND MASTER EXPLORATION")
    print(f"{'=' * 70}")

    candidates = {
        "fund_house": ["fund_house", "amc", "amc_name"],
        "category": ["category", "scheme_category"],
        "sub_category": ["sub_category", "subcategory"],
        "risk_grade": ["risk_grade", "riskometer", "risk"],
    }

    for label, possible_cols in candidates.items():
        found = next((c for c in possible_cols if c in df.columns), None)
        if found:
            uniques = df[found].dropna().unique()
            print(f"\n{label} (column '{found}') — {len(uniques)} unique values:")
            print(sorted(map(str, uniques)))
        else:
            print(f"\n{label}: no matching column found (looked for {possible_cols})")


def validate_amfi_codes(fund_master: pd.DataFrame, nav_history: pd.DataFrame) -> dict:
    """Step 7: confirm every fund_master code exists in nav_history."""
    print(f"\n{'=' * 70}")
    print("AMFI CODE VALIDATION: fund_master vs nav_history")
    print(f"{'=' * 70}")

    fm_col = find_code_column(fund_master)
    nh_col = find_code_column(nav_history)

    if not fm_col or not nh_col:
        msg = f"Could not locate code columns (fund_master='{fm_col}', nav_history='{nh_col}')"
        logger.warning(msg)
        return {"status": "SKIPPED", "reason": msg}

    fm_codes = set(fund_master[fm_col].dropna().unique())
    nh_codes = set(nav_history[nh_col].dropna().unique())

    missing_in_nav = fm_codes - nh_codes
    missing_in_master = nh_codes - fm_codes

    print(f"fund_master unique codes: {len(fm_codes)}")
    print(f"nav_history unique codes: {len(nh_codes)}")
    print(f"Codes in fund_master but missing from nav_history: {len(missing_in_nav)}")
    if missing_in_nav:
        print(f"  e.g.: {list(missing_in_nav)[:10]}")
    print(f"Codes in nav_history but missing from fund_master: {len(missing_in_master)}")
    if missing_in_master:
        print(f"  e.g.: {list(missing_in_master)[:10]}")

    return {
        "status": "OK",
        "fund_master_col": fm_col,
        "nav_history_col": nh_col,
        "fm_unique": len(fm_codes),
        "nh_unique": len(nh_codes),
        "missing_in_nav": len(missing_in_nav),
        "missing_in_master": len(missing_in_master),
    }


def main():
    csv_files = discover_csvs(RAW_DIR)
    if not csv_files:
        return

    loaded = {}
    profiles = []

    for path in csv_files:
        try:
            df = load_csv(path)
        except Exception as exc:
            logger.error("Failed to load %s: %s", path.name, exc)
            continue

        loaded[path.stem] = df
        profiles.append(profile_dataframe(path.name, df))

    print(f"\n{'=' * 70}")
    print(f"INGESTION SUMMARY — {len(loaded)} file(s) loaded")
    print(f"{'=' * 70}")
    summary_df = pd.DataFrame(profiles)[["file", "rows", "cols", "duplicates"]]
    print(summary_df.to_string(index=False))

    # Steps 6 & 7: targeted checks if the relevant files are present
    fund_master_key = next((k for k in loaded if "fund_master" in k.lower()), None)
    nav_history_key = next((k for k in loaded if "nav_history" in k.lower()), None)

    if fund_master_key:
        explore_fund_master(loaded[fund_master_key])
    else:
        logger.info("No file matching 'fund_master' found — skipping fund master exploration.")

    if fund_master_key and nav_history_key:
        validate_amfi_codes(loaded[fund_master_key], loaded[nav_history_key])
    else:
        logger.info(
            "Need both 'fund_master' and 'nav_history' files for AMFI code validation "
            "(found fund_master=%s, nav_history=%s).",
            bool(fund_master_key), bool(nav_history_key),
        )


if __name__ == "__main__":
    main()
