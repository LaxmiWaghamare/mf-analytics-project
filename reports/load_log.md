# NAV Data Load Log

Record of mutual fund schemes successfully loaded into `mf_analytics` MySQL database,
using the **AMFI-code-verified** scheme list (see `reports/data_quality_summary.md` for
how these codes were confirmed against the live mfapi.in API after the ticket's original
codes were found to be stale/mismatched).

## Loaded — 2026-06-22

| AMFI Code | Scheme Name | AMC | NAV Rows | Date Range |
|---|---|---|---|---|
| 118632 | Nippon India Large Cap Fund - Direct Plan - Growth | Nippon India Mutual Fund | 3,312 | 2013-01-02 → 2026-06-19 |
| 119018 | HDFC Large Cap Fund - Direct Plan - Growth | HDFC Mutual Fund | 3,313 | 2013-01-01 → 2026-06-19 |
| 119598 | SBI Large Cap Fund - Direct Plan - Growth | SBI Mutual Fund | 3,321 | 2013-01-02 → 2026-06-19 |
| 120152 | Kotak Large Cap Fund - Direct - Growth | Kotak Mahindra Mutual Fund | 3,311 | 2013-01-02 → 2026-06-19 |
| 120465 | Axis Large Cap Fund - Direct Plan - Growth | Axis Mutual Fund | 3,321 | 2013-01-02 → 2026-06-19 |
| 120586 | ICICI Prudential Large Cap Fund (erstwhile Bluechip) - Direct Plan - Growth | ICICI Prudential Mutual Fund | 3,313 | 2013-01-02 → 2026-06-22 |
| 125497 | SBI Small Cap Fund - Direct Plan - Growth | SBI Mutual Fund | 3,105 | 2013-11-18 → 2026-06-19 |

**Total: 7 schemes, 6 AMCs, 22,996 NAV rows.**

All 6 large-cap schemes from the corrected ticket list (HDFC, SBI, ICICI, Nippon, Axis, Kotak) are now loaded and verified — the full intended scheme set is complete.

## Still pending

## How this was loaded

```bash
python3 load_nav_json.py data/raw/<file>.json
```

Each load is idempotent — re-running on an already-loaded file inserts 0 new rows
(verified for 125497, see commit history).

## Still pending

- The original 10 provided CSV datasets (separate from the live NAV fetch) — not yet supplied.
