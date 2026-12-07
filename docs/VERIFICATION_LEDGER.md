# Verification Ledger

**Rule of the house:** no number is published unless it survives two engines. Every claim below was produced by SQL against the `marketplace_metrics` star schema and independently re-derived in pandas over the cleaned CSVs (or by a live formula inside the Excel workbook). Status is recorded verbatim — a MISMATCH here would be a finding, not a failure to hide.

## 1. Claim ledger

| ID | Claim | Value | Source (engine 1) | Re-derivation (engine 2) | Status |
|---|---|---|---|---|---|
| C-01 | GMV delivered (BRL) | 15419773.75 | Q01 (SQL) | pandas re-derivation → 15419773.75 | MATCH |
| C-02 | AOV delivered (BRL) | 159.83 | Q02 (SQL) | pandas re-derivation → 159.83 | MATCH |
| C-03 | Repeat customer rate (%) | 3.0 | Q06 (SQL) | pandas re-derivation → 3.0 | MATCH |
| C-04 | Repeat revenue share (%) | 5.6 | Q07 (SQL) | pandas re-derivation → 5.6 | MATCH |
| C-05 | Arrived-early share (%) | 91.88 | Q20 (SQL) | pandas re-derivation → 91.89 | MATCH |
| C-06 | Late-order avg review score | 2.57 | Q13 (SQL) | pandas re-derivation → 2.57 | MATCH |
| C-07 | Credit-card paid share (%) | 78.46 | Q05 (SQL) | pandas re-derivation → 78.46 | MATCH |
| C-08 | Top seller decile revenue share (%) | 66.29 | Q18 (SQL) | pandas re-derivation → 66.29 | MATCH |
| C-09 | São Paulo seller revenue share (%) | 64.57 | Q19 (SQL) | pandas re-derivation → 64.57 | MATCH |
| C-10 | fact_orders row count equals raw orders file | 99,441 | schema load check | pandas count of raw orders → 99,441 | MATCH |
| C-11 | GMV load integrity: SQL star schema vs pandas frame | 15,419,773.75 | 02_build_schema.py check | pandas groupby-sum on cleaned items → 15,419,773.75 | MATCH |
| C-12 | Average review score: SQL vs pandas | 4.0864 | 02_build_schema.py check | pandas mean on latest-review-per-order → 4.0864 | MATCH |
| C-13 | Excel Review: GMV total (BRL) | 15,419,773.75 | workbook 'Review' sheet | live formula → observed 15419773.75 | PASS |
| C-14 | Excel Review: Delivered orders | 96,478 | workbook 'Review' sheet | live formula → observed 96478 | PASS |
| C-15 | Excel Review: Revenue via states = GMV | 15,419,773.75 | workbook 'Review' sheet | live formula → observed 15419773.75 | PASS |
| C-16 | Excel Review: On-time % (overall) | 0.9189 | workbook 'Review' sheet | live formula → observed 0.9189 | PASS |
| C-17 | Excel Review: Top-15 category share of GMV | 0.7647 | workbook 'Review' sheet | live formula → observed 0.7647 | PASS |
| C-18 | Excel Review: State sheet row count (states) | 27 | workbook 'Review' sheet | live formula → observed 27 | PASS |

**Result: 18/18 verified.** Two discrepancies were caught and *fixed at build time* (they are part of the project's history, not hidden):

- Q05 payment mix originally divided delivered payments by an unfiltered denominator (75.59% vs 78.46% for credit cards) — denominator corrected to delivered-only; both engines now agree.
- Q07 repeat-revenue originally counted a person's orders across all statuses while Q06 counted delivered only (5.84% vs 5.60%) — definition aligned to delivered-only; both engines now agree.

One apparent mismatch is a precision artifact, not a data one: C-05 shows **91.88 (SQL) vs 91.89 (pandas)** because 10 of the 96,470 timed deliveries land within ~7 minutes early — the raw delay for those parcels sits between −0.005 and 0 days, which the star schema's DECIMAL(10,2) `delay_days` column rounds to 0.00 (so SQL's `delay_days < 0` counts them as not-early, 91.8773%), while pandas compares raw timestamps and counts them as early (91.8876%). Both engines are correct under their stated definitions; the check's 0.02 tolerance absorbs the one-display-unit difference.

## 2. Query index (Q01–Q20)

| ID | Module | Question | Result rows | Export |
|---|---|---|---|---|
| Q01 | A | How much revenue did the marketplace clear in the window? USE: headline GMV in README/dashboard | 1 | `data/audit/query_results/Q01.csv` |
| Q02 | A | What is the average order value (AOV) for delivered orders? | 1 | `data/audit/query_results/Q02.csv` |
| Q03 | A | What is the monthly revenue trend and month-over-month growth? | 23 | `data/audit/query_results/Q03.csv` |
| Q04 | A | How seasonal is demand across the calendar year? | 12 | `data/audit/query_results/Q04.csv` |
| Q05 | A | How do customers pay, and how far do they stretch installments? | 4 | `data/audit/query_results/Q05.csv` |
| Q06 | B | What share of customers ever order twice? (repeat customer rate) NOTE: a person is customer_unique_id; each order carries a fresh customer_id (Q-11), so the person-level order count must count DISTINCT customer_id | 1 | `data/audit/query_results/Q06.csv` |
| Q07 | B | How much revenue comes from customers who ordered more than once? | 1 | `data/audit/query_results/Q07.csv` |
| Q08 | B | Do customers return in later months? (cohort retention matrix) | 23 | `data/audit/query_results/Q08.csv` |
| Q09 | B / E | Where do the customers and the revenue sit? (top states) | 27 | `data/audit/query_results/Q09.csv` |
| Q10 | B | How is customer lifetime spend distributed? (decile cuts) | 10 | `data/audit/query_results/Q10.csv` |
| Q11 | C | What share of delivered orders arrive on or before the promised date, and how does that move month to month? | 23 | `data/audit/query_results/Q11.csv` |
| Q12 | C | How long do deliveries actually take, by customer region? | 27 | `data/audit/query_results/Q12.csv` |
| Q13 | C / D | What does lateness do to review scores? | 2 | `data/audit/query_results/Q13.csv` |
| Q14 | C | What does logistics cost relative to the basket, by customer state? | 27 | `data/audit/query_results/Q14.csv` |
| Q15 | D | Which product categories earn the most, and how satisfied are their buyers? | 15 | `data/audit/query_results/Q15.csv` |
| Q16 | D | How are review scores distributed, split by delivery timeliness? | 5 | `data/audit/query_results/Q16.csv` |
| Q17 | D | Per category: volume, revenue and satisfaction together (the raw material for the revenue-vs-satisfaction correlation) | 58 | `data/audit/query_results/Q17.csv` |
| Q18 | E | How concentrated is revenue among sellers? (decile cut) | 10 | `data/audit/query_results/Q18.csv` |
| Q19 | E | Where do sellers sit, and how much revenue flows through each state? | 22 | `data/audit/query_results/Q19.csv` |
| Q20 | C | How generous is the delivery promise? (share arriving early, avg buffer between promise and reality) | 1 | `data/audit/query_results/Q20.csv` |

## 3. Load-time integrity checks

Run automatically by `pipeline/02_build_schema.py`; any failure aborts the build (`data/audit/schema_manifest.json`):

- `GMV: SQL vs pandas (delivered)`: sql=15419773.75 pandas=15419773.75 → OK
- `fact_orders rows vs raw orders`: sql=99441 pandas=99441 → OK
- `avg review score: SQL vs pandas`: sql=4.0864 pandas=4.0864 → OK

## 4. How to re-verify anything yourself

```bash
# 1. download the data (public, no login)
mkdir -p data/raw
curl -L -o data/raw/olist.zip "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
unzip -o data/raw/olist.zip -d data/raw

# 2. run the pipeline (01 → 08); see README for the MySQL step
python3 pipeline/01_ingest_audit.py && python3 pipeline/02_build_schema.py
python3 pipeline/03_run_queries.py && python3 pipeline/04_analysis.py

# 3. re-run any single question
mysql -u root marketplace_metrics < <(sed -n '/@QUERY Q13/,/;/p' sql/query_library.sql)
```

## 5. Cross-check culture

Where the two engines disagreed, the disagreement was investigated and resolved into a **documented definition change**, not a silent patch — the same method provenance discipline used across this portfolio. The Excel workbook embeds six of these checks as **live formulas** (sheet `Review`), so the file audits itself every time it opens.
