# Mutual Fund Analytics Project

End-to-end mutual fund data pipeline: ingestion, processing, analysis, and dashboarding.

## Project Structure

```
mf-analytics-project/
├── data/
│   ├── raw/            # Untouched source data (provided CSVs, raw API pulls)
│   └── processed/      # Cleaned / transformed data ready for analysis
├── notebooks/          # Jupyter notebooks for exploration & analysis
├── sql/                # SQL scripts (schema, queries, views)
├── dashboard/          # Dashboard app code (e.g. Streamlit/Dash/Plotly)
├── reports/            # Generated reports, summaries, exports
├── requirements.txt    # Python dependencies
└── .gitignore
```

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Day 1 — Project Setup + Data Ingestion (ETL)

- [x] Project folder structure created
- [x] Git repo initialised
- [x] Dependencies installed / requirements.txt created (incl. pymysql for MySQL)
- [x] MySQL schema created (`sql/schema.sql`) — 10 tables, tested against live MariaDB
- [x] Fetch live NAV from mfapi.in — **note:** ticket's original codes were stale (5 of 6 funds renamed Bluechip/Top 100 → Large Cap); corrected codes identified and verified, see `reports/data_quality_summary.md`
- [x] Fetch NAV for key schemes — all 6 large-cap schemes loaded (corrected codes) + bonus SBI Small Cap
- [x] AMFI code validation + data quality summary (`reports/data_quality_summary.md`)
- [x] NAV data loaded into MySQL — see `reports/load_log.md` (7 schemes, 22,996 rows)
- [ ] Load 10 provided CSV datasets — **not yet supplied**
- [ ] Explore fund master fields (fund houses, categories, sub-categories, risk grades) — pending the 10 CSVs
- [ ] Final "Day 1: Data ingestion complete" commit — pending the above

## Scripts

- `data_ingestion.py` — loads and inspects the 10 source CSVs
- `live_nav_fetch.py` — pulls live NAV data from mfapi.in for target schemes
