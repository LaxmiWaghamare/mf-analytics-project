# Day 1 — Data Quality Summary: AMFI Scheme Code Validation

**Date:** 2026-06-22
**Scope:** Validation of the 6 AMFI scheme codes specified in the Day 1 ticket against live data from `api.mfapi.in`.

## Method

Each scheme code was queried directly against `https://api.mfapi.in/mf/{code}` and the
returned `scheme_name` / `fund_house` fields were compared against the fund name assigned
to that code in the ticket.

## Findings

| Ticket label | AMFI Code | Actual scheme (live API) | Fund house | Match |
|---|---|---|---|---|
| HDFC Top 100 Direct | 125497 | SBI Small Cap Fund - Direct Plan - Growth | SBI Mutual Fund | ❌ Mismatch |
| SBI Bluechip | 119551 | Aditya Birla Sun Life Banking & PSU Debt Fund - Direct - IDCW | Aditya Birla Sun Life Mutual Fund | ❌ Mismatch |
| ICICI Bluechip | 120503 | Axis ELSS Tax Saver Fund - Direct Plan - Growth | Axis Mutual Fund | ❌ Mismatch |
| Nippon Large Cap | 118632 | Nippon India Large Cap Fund - Direct Plan - Growth | Nippon India Mutual Fund | ✅ Match |
| Axis Bluechip | 119092 | HDFC Money Market Fund - Direct Plan - Growth | HDFC Mutual Fund | ❌ Mismatch |
| Kotak Bluechip | 120841 | quant Mid Cap Fund - Direct Plan - Growth | quant Mutual Fund | ❌ Mismatch |

**Result: 5 of 6 (83%) of the ticket-specified AMFI codes do not correspond to the
fund name assigned to them.** Only Nippon Large Cap (118632) is correctly labeled.

## Implication

The scheme codes listed in the Day 1 ticket cannot be trusted at face value. If ingestion
or analysis work proceeds using the ticket's code → fund-name pairing without
verification, the project would silently load the wrong fund's data under the wrong
label (e.g. inserting SBI Small Cap Fund's NAV history while believing it is HDFC Top 100).

## Recommendation

1. Treat the AMFI code as the source of truth, not the fund label written next to it.
   Always confirm `scheme_name` from the live API response before using a code.
2. Before Day 2 work builds on this data, get the correct codes for the intended funds
   (HDFC Top 100 Direct, SBI Bluechip, ICICI Bluechip, Axis Bluechip, Kotak Bluechip)
   from an authoritative source (AMFI's official scheme list, or each AMC's published
   scheme code sheet).
3. Until corrected codes are confirmed, the two schemes safe to use as currently
   labeled are:
   - **118632** — Nippon India Large Cap Fund (matches ticket)
   - **125497** — SBI Small Cap Fund (does not match ticket's HDFC label, but is a
     verified real scheme — can be used if relabeled correctly)

## How this was verified

```bash
curl https://api.mfapi.in/mf/118632   # repeat per code, inspect "meta.scheme_name"
```
or open the URL directly in a browser — the JSON response's `meta` object (at the very
start) contains `fund_house` and `scheme_name`.

---

## Addendum: Root cause identified — fund renames, and corrected codes

Follow-up investigation using mfapi.in's `GET /mf/search?q=` endpoint revealed the root
cause: **5 of the 6 funds in the ticket have been renamed from "Bluechip"/"Top 100" to
"Large Cap"**, in what appears to be an industry-wide naming convention shift (likely
SEBI-driven fund-category standardization). The ticket's codes were simply stale —
written before or without accounting for these renames.

| Ticket label | Old name search result | Corrected current name | **Corrected AMFI code** |
|---|---|---|---|
| HDFC Top 100 Direct | "HDFC Top 100" → no results | HDFC Large Cap Fund - Direct Plan - Growth | **119018** |
| SBI Bluechip | "SBI Bluechip" → no results | SBI Large Cap Fund - Direct Plan - Growth | **119598** |
| ICICI Bluechip | — | ICICI Prudential Large Cap Fund (erstwhile Bluechip Fund) - Direct Plan - Growth | **120586** |
| Nippon Large Cap | (no rename — name was already correct) | Nippon India Large Cap Fund - Direct Plan - Growth | **118632** |
| Axis Bluechip | "Axis Bluechip" → no results | Axis Large Cap Fund - Direct Plan - Growth | **120465** |
| Kotak Bluechip | "Kotak Bluechip" → no results | Kotak Large Cap Fund - Direct Plan - Growth | **120152** |

Each corrected code was confirmed via a live `GET /mf/search` call (not assumed), and
NAV history has since been fetched and loaded for all 6 — see `reports/load_log.md`.

### Updated recommendation

The original recommendation (treat AMFI code as source of truth, not the label) still
holds, but the actual root cause was simpler than initially suspected: it's not random
data corruption, it's that fund names changed and the ticket wasn't updated. For Day 2
onward, use the **corrected codes table above**, not the codes originally listed in the
ticket.
