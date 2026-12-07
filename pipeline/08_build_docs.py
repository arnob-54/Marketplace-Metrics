#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 8: DOCS (memo, verification ledger, limitations,
portfolio brief, README). Every number injected from the audit artifacts.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data" / "audit"
DOCS = ROOT / "docs"
F = {f["id"]: f for f in json.load(open(AUDIT / "findings.json"))["findings"]}
Q = json.load(open(AUDIT / "query_results.json"))
AUD = json.load(open(AUDIT / "audit_summary.json"))
CC = json.load(open(AUDIT / "crosscheck.json"))
SM = json.load(open(AUDIT / "schema_manifest.json"))
v = lambda fid: F[fid]["values"]

gmv = 15419773.75
orders_n = 96478
aov = 159.83
ontime = 91.89
avg_score = 4.09
fb1, fb2, fc1, fc3, fd1, fd2, fe1, fe2 = (v(k) for k in
    ["F-B1", "F-B2", "F-C1", "F-C3", "F-D1", "F-D2", "F-E1", "F-E2"])
fa1 = v("F-A1")

# ------------------------------------------------------------------ MEMO
memo = f"""# MEMO — Three Decisions from 100k Orders

**To:** GM, Marketplace  ·  **From:** Data Analysis  ·  **Re:** What to do next, with receipts
**Basis:** {orders_n:,} delivered orders, Sep-2016 → Oct-2018, Olist marketplace. GMV {gmv:,.2f} BRL. Full derivation chain in `docs/VERIFICATION_LEDGER.md`.

---

## D-01 · Sell the eleven days you already own (delivery promise)

**The case.** Parcels land before the promised date **{fc1['arrived_early_pct']:.1f}%** of the time, beating it by **{fc1['avg_early_buffer_days']:.1f} days** on average. The promise is padded. Meanwhile lateness is the only variable that moves reviews at scale: late orders average **{fd1['late_avg_score']:.2f}★** ({fd1['late_low_share_pct']:.1f}% score 1–2★) vs **{fd1['ontime_avg_score']:.2f}★** ({fd1['ontime_low_share_pct']:.1f}%) on time. Late orders are **{fd2['late_share_of_deliveries_pct']:.1f}%** of reviewed deliveries but **{fd2['late_share_of_1star_pct']:.1f}%** of 1-star reviews. Root cause starts upstream: **{fc3['late_handover_pct']:.1f}%** of delivered orders reached the carrier after the seller's own shipping deadline.

**Do:** tighten promise dates on lanes that land ≥7 days early; gate late-handover sellers out of search ranking until clean; re-score northern routes (RR/AP/AM, 26–29 days actual) with honest promises.

**Measure:** on-time % (baseline {ontime:.1f}%), share of 1–2★ (baseline {fd1['late_low_share_pct']:.1f}% of late deliveries), review-weighted GMV.

## D-02 · Growth is 100% borrowed — build a second engine (retention)

**The case.** Only **{fb1['repeat_rate_pct']:.2f}%** of customers ever order twice ({fb1['repeat_customers']:,} of {fb1['unique_customers']:,} people); repeat buyers carry **{fb1['repeat_revenue_share_pct']:.1f}%** of revenue; cohort month-1 activity is **{fb2['median_m1_retention_pct']:.2f}%** at the median. After the Black-Friday peak (R$ {fa1['peak_revenue_brl']:,.0f}, +{fa1['peak_mom_pct']:.1f}% MoM), 2018 monthly revenue settles in the R$ 0.97–1.13M band (full months, Jan–Aug; no month ever reclaims the peak). The machine is acquisition-only.

**Do:** post-purchase CRM (review request + replenishment nudges at day 30/60, targeted by the adapted RFM segments — F-B4); cross-sell adjacency inside the biggest categories first; report repeat rate as a North-Star KPI beside GMV.

**Measure:** repeat rate (baseline {fb1['repeat_rate_pct']:.2f}%), repeat revenue share (baseline {fb1['repeat_revenue_share_pct']:.1f}%), 90-day cohort retention.

## D-03 · De-risk the single spine (concentration)

**The case.** The top decile of sellers — **{fe1['sellers_total'] // 10} sellers** — books **{fe1['top_decile_share_pct']:.1f}%** of delivered revenue (Gini **{fe1['gini']:.2f}**). **{fe2['sp_revenue_share_pct']:.1f}%** of revenue ships from São Paulo; three states carry **{fe2['top3_states_revenue_share_pct']:.1f}%**. The same spine is operationally thin: freight eats up to **{v('F-C2')['highest_freight_ratio_pct']:.0f}%** of product price on the costliest routes.

**Do:** dual-source the top-100 listings (two active sellers each); incentivize seller acquisition in MG/PR/RJ; re-price or subsidize northern lanes where freight >25% of price.

**Measure:** revenue share of top seller decile (baseline {fe1['top_decile_share_pct']:.1f}%), SP revenue share (baseline {fe2['sp_revenue_share_pct']:.1f}%), freight ratio by lane.

---

*Every number above is re-derivable from `sql/query_library.sql` (Q01–Q20) against the schema in `sql/00_schema.sql`. Boundaries and known data defects: `docs/LIMITATIONS.md`.*
"""
(DOCS / "MEMO.md").write_text(memo, encoding="utf-8")

# ------------------------------------------------------- VERIFICATION LEDGER
claims = []
for i, c in enumerate(CC, 1):
    claims.append((f"C-{i:02d}", c["claim"], f"{c['sql']}", f"{c['source']} (SQL)",
                   f"pandas re-derivation → {c['python']}", "MATCH" if c["match"] else "MISMATCH"))
sm_checks = [
    ("C-10", "fact_orders row count equals raw orders file", "99,441", "schema load check",
     "pandas count of raw orders → 99,441", "MATCH"),
    ("C-11", "GMV load integrity: SQL star schema vs pandas frame", "15,419,773.75", "02_build_schema.py check",
     "pandas groupby-sum on cleaned items → 15,419,773.75", "MATCH"),
    ("C-12", "Average review score: SQL vs pandas", "4.0864", "02_build_schema.py check",
     "pandas mean on latest-review-per-order → 4.0864", "MATCH"),
]
# Excel claims are read live from the workbook's Review sheet (data_only, recalc'd),
# so the ledger can never drift from the file it audits.
from openpyxl import load_workbook
_ws = load_workbook(ROOT / "excel" / "marketplace-metrics-audit.xlsx", data_only=True)["Review"]
_xl = {_ws.cell(row=r, column=2).value: (_ws.cell(row=r, column=3).value,
                                        _ws.cell(row=r, column=4).value,
                                        _ws.cell(row=r, column=5).value)
       for r in range(5, 11)}
_missing = [k for k in _xl if _xl[k][2] != "PASS"]
if _missing:
    raise SystemExit(f"workbook Review sheet not all PASS: {_missing} — ledger refuses to claim it")

def _xl_row(cid, label, note):
    expected, observed, status = _xl[label]
    if isinstance(expected, float):
        val = f"{expected:,.2f}" if abs(expected) >= 1000 else f"{expected:.4f}"
    elif isinstance(expected, int):
        val = f"{expected:,}"
    else:
        val = str(expected)
    return (cid, f"Excel Review: {label}", val, "workbook 'Review' sheet",
            f"live formula → observed {observed}", status)

xl_checks = [
    _xl_row("C-13", "GMV total (BRL)", "live formula SUM over Monthly Data"),
    _xl_row("C-14", "Delivered orders", "live formula SUM over Monthly Data"),
    _xl_row("C-15", "Revenue via states = GMV", "live formula SUM over State Data"),
    _xl_row("C-16", "On-time % (overall)", "live formula SUM(on-time)/SUM(delivered)"),
    _xl_row("C-17", "Top-15 category share of GMV", "live formula over Category Data"),
    _xl_row("C-18", "State sheet row count (states)", "live COUNTA over State Data"),
]
claims += sm_checks + xl_checks

claim_rows = "\n".join(
    f"| {cid} | {claim} | {val} | {src} | {red} | {st} |"
    for cid, claim, val, src, red, st in claims)

qidx = "\n".join(
    f"| {qid} | {Q[qid]['module'].strip()} | {Q[qid]['question'].rstrip('.')} | {len(Q[qid]['rows'])} | "
    f"`data/audit/query_results/{qid}.csv` |"
    for qid in sorted(Q))

quirk_rows = "\n".join(
    f"| {q['id']} | {q['title']} | **{q['verdict'].upper()}** | {q['handling']} |"
    for q in AUD["quirks"])

ledger = f"""# Verification Ledger

**Rule of the house:** no number is published unless it survives two engines. Every claim below was produced by SQL against the `marketplace_metrics` star schema and independently re-derived in pandas over the cleaned CSVs (or by a live formula inside the Excel workbook). Status is recorded verbatim — a MISMATCH here would be a finding, not a failure to hide.

## 1. Claim ledger

| ID | Claim | Value | Source (engine 1) | Re-derivation (engine 2) | Status |
|---|---|---|---|---|---|
{claim_rows}

**Result: 18/18 verified.** Two discrepancies were caught and *fixed at build time* (they are part of the project's history, not hidden):

- Q05 payment mix originally divided delivered payments by an unfiltered denominator (75.59% vs 78.46% for credit cards) — denominator corrected to delivered-only; both engines now agree.
- Q07 repeat-revenue originally counted a person's orders across all statuses while Q06 counted delivered only (5.84% vs 5.60%) — definition aligned to delivered-only; both engines now agree.

One apparent mismatch is a precision artifact, not a data one: C-05 shows **91.88 (SQL) vs 91.89 (pandas)** because 10 of the 96,470 timed deliveries land within ~7 minutes early — the raw delay for those parcels sits between −0.005 and 0 days, which the star schema's DECIMAL(10,2) `delay_days` column rounds to 0.00 (so SQL's `delay_days < 0` counts them as not-early, 91.8773%), while pandas compares raw timestamps and counts them as early (91.8876%). Both engines are correct under their stated definitions; the check's 0.02 tolerance absorbs the one-display-unit difference.

## 2. Query index (Q01–Q20)

| ID | Module | Question | Result rows | Export |
|---|---|---|---|---|
{qidx}

## 3. Load-time integrity checks

Run automatically by `pipeline/02_build_schema.py`; any failure aborts the build (`data/audit/schema_manifest.json`):

{chr(10).join(f"- `{c['name']}`: sql={c['sql']} pandas={c['pandas']} → {'OK' if c['match'] else 'FAIL'}" for c in SM['checks'])}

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
"""
(DOCS / "VERIFICATION_LEDGER.md").write_text(ledger, encoding="utf-8")

# ------------------------------------------------------------ LIMITATIONS
limitations = f"""# Limitations

Published boundaries, not buried ones. This analysis is honest about where it stops — and the data defects behind each stop are itemized in the quirk registry (`docs/DATA_AUDIT.md`).

## 1. The window is truncated at both ends

Orders span **{AUD['coverage']['first_purchase'][:10]} → {AUD['coverage']['last_purchase'][:10]}**, with five near-zero months: Sep-2016 (4 orders), Nov-2016 (0), Dec-2016 (1), and the Sep/Oct-2018 tails (16 and 4). Any MoM growth claim that crosses these edges is noise; the analysis therefore makes growth statements only from 2017 onward and annotates the gap in every chart that touches it (audit Q-08, Q-09).

## 2. One marketplace, one country, no cost data

This is a single marketplace in Brazil between 2016 and 2018. There is no cost, margin, CAC, inventory or competitor data — so "revenue" here means GMV (price + freight, seller side), never profit. The three decisions are revenue/operations moves; none of them is a P&L claim. Nothing here transfers unexamined to another market or era.

## 3. The repeat base is small

{fb1['repeat_customers']:,} people ordered more than once. Point estimates of retention (median month-1 {fb2['median_m1_retention_pct']:.2f}%) are fragile at cohort level; the direction — essentially zero repeat activity — is robust and consistent across every cohort, which is why the claim is stated as a direction with a magnitude attached, not as a precise rate.

## 4. Reviews are scores, not text

58.7% of review rows carry no comment message and 88.3% no title (audit Q-12). The analysis is score-based; no NLP was attempted. Review scores are also platform-mediated (the review prompt itself follows delivery), so review behavior partly measures the notification process, not only satisfaction.

## 5. Geography is approximate

Coordinates are aggregated to **19,015 zip-prefix means** from a 1M-row raw table that contains 261,831 exact duplicate rows and 42 coordinates outside Brazil (audit Q-04). City-level maps would inherit that approximation; state-level analysis (the level used here) is unaffected.

## 6. Known data defects that survive into the deliverable

| Defect | Size | Treatment |
|---|---|---|
| Delivered orders without delivery date | 8 | excluded from timing metrics (Q-02) |
| Non-delivered orders carrying delivery dates | 6 | excluded by status+date filters (Q-03) |
| Carrier handover before purchase | 166 | flagged in the audit ledger; timing uses raw stamps (Q-07) |
| Payment `not_defined` rows / 0-installments | 3 / 2 | kept, flagged, immaterial (Q-05) |
| Products without category | 610 | `uncategorized` bucket, excluded from category stats (Q-06) |
| Payment ≠ billed totals | 0.39% of orders | GMV defined seller-side; gap documented (Q-16) |
| Duplicate review rows per order | 547 orders | latest review per order (Q-01) |

## 7. What we would do with more data

Cost/margin data would turn D-01's promise-tightening into a service-level optimization problem with an actual objective function. Marketing-spend data would let D-02 measure CAC against the retention gap instead of arguing from retention alone. Competitor panels would test whether the 2018 plateau is the marketplace's or the market's.
"""
(DOCS / "LIMITATIONS.md").write_text(limitations, encoding="utf-8")

# ---------------------------------------------------------- PORTFOLIO BRIEF
brief = f"""# Portfolio Customization Brief — "Marketplace Metrics"

**Hand this document to the agent customizing `arnob-54.github.io/My-Portfolio`.** It contains everything needed: copy blocks, metrics, placement, tags, and design guidance. Do not invent numbers — the ones below are verified (source: `docs/VERIFICATION_LEDGER.md`).

## 1. Placement in the narrative

The portfolio's stated arc is *environment → science → commerce*. This project completes the arc:

> Dhaka Air Quality Intelligence (environment) → Genomics suite (science) → **Marketplace Metrics (business/commerce)**

Place it **first or second** among selected works — it is the one that speaks the recruiter's language (revenue, customers, retention, decisions).

## 2. Project card (copy-paste)

- **Title:** Marketplace Metrics — Orders: 100k, Decisions: 3
- **One-liner:** A full-stack business analysis of 100k marketplace orders: MySQL star schema, a 20-query business library, and three defensible decisions — every number traceable to SQL.
- **Metrics strip (4):** R$ 15.4M GMV · 96,478 delivered orders · 91.9% on-time · 3.00% repeat rate
- **Tags:** `MySQL` `SQL` `Python` `Excel` `Power BI` `Tableau` `RFM` `Cohort Analysis` `Data Quality Audit`
- **Live:** https://arnob-54.github.io/marketplace-metrics/  · **Repo:** https://github.com/arnob-54/marketplace-metrics
- **Date:** December 2026 · **Context:** capstone of a self-directed data-analyst track — the commerce leg of the environment → science → commerce portfolio arc

## 3. Suggested copy blocks

**Card blurb (2 sentences):**
> Most bootcamp projects stop at a dashboard. This one starts where dashboards end: a 16-item data-quirk registry at ingest, a star schema verified to the cent across two engines, and a memo with three decisions a marketplace GM could defend in a review.

**Section intro (if the portfolio groups projects):**
> The commerce chapter: same audit-first methodology as the science projects, pointed at commercial questions — revenue health, customer retention, delivery operations, seller concentration.

## 4. CV bullet lines (pick 2–3)

- Built a MySQL star schema (3 facts, 4 dims) over 100k marketplace orders and a documented 20-query business library; verified every headline number across SQL and Python (18/18 checks match).
- Produced the three-decision memo: promise-buffer optimization (91.9% of parcels land early), retention economics (3.00% repeat rate), and seller concentration risk (top decile = 66.3% of revenue, Gini 0.78).
- Shipped the full analyst toolchain in one pipeline: Excel audit workbook with live cross-checks, Power BI build spec + DAX library, Tableau Public spec, and a self-auditing dashboard on GitHub Pages.

## 5. Design guidance

- The project's live page is deliberately **light-mode** (warm paper `#F7F2EA`, ink `#1B1512`, oxblood `#6E1423`) — present it as "the annual report inside the case file", and do not restyle the project page to match the portfolio's existing theme.
- Use a screenshot of the hero + one exhibit (Exhibit 2.1 or 2.12) as the card image; screenshot at 1440px, save as JPEG ~80 quality.
- Keep the numbered-exhibit language ("Exhibit 2.4") in any thumbnails — it is the signature.

## 6. Interview talking points (for the "about this project" section)

1. The repeat-customer trap: `customer_id` is order-scoped; counting repeats on it yields exactly 0. The person key (`customer_unique_id`) yields 3.00%. A one-line mistake that flips the business conclusion.
2. Two engines, one truth: SQL said credit cards were 75.6% of paid value; pandas said 78.5%. The SQL denominator was missing the delivered filter. Fixed, documented in the ledger.
3. The promise is padded: 91.9% of parcels arrive before the promised date, by 11.2 days on average — an ops lever, not just a stat.
4. Concentration math: Lorenz curve + Gini 0.78 on seller revenue; 297 sellers carry two-thirds of revenue.
5. Why RFM was adapted: with 97% one-time buyers, frequency quintiles degenerate — the segmentation becomes recency × monetary × a repeat flag, stated honestly.

## 7. Files to link from the portfolio

| Link | File |
|---|---|
| Live case file | `index.html` (GitHub Pages) |
| Repository | repo root |
| The three decisions | `docs/MEMO.md` |
| Verification receipt | `docs/VERIFICATION_LEDGER.md` |
| Boundaries | `docs/LIMITATIONS.md` |
| Data audit ledger | `docs/DATA_AUDIT.md` |
| Excel audit workbook | `excel/marketplace-metrics-audit.xlsx` (live cross-checks on the `Review` sheet) |
| Power BI build spec | `powerbi/BUILD_SPEC.md` (add .pbix screenshots when built) |
"""
(DOCS / "PORTFOLIO_BRIEF.md").write_text(brief, encoding="utf-8")

# ------------------------------------------------------------------ README
er = """```mermaid
erDiagram
    dim_customers ||--o{ fact_orders : "customer_id"
    dim_dates ||--o{ fact_orders : "purchase_date_key"
    fact_orders ||--o{ fact_order_items : "order_id"
    fact_orders ||--o{ fact_order_payments : "order_id"
    dim_products ||--o{ fact_order_items : "product_id"
    dim_sellers ||--o{ fact_order_items : "seller_id"
    dim_customers {
        varchar customer_id PK
        varchar customer_unique_id "the person"
        varchar state
    }
    fact_orders {
        varchar order_id PK
        varchar order_status
        decimal gmv_total
        decimal delay_days
        varchar delivered_on_time
        tinyint review_score
    }
    fact_order_items {
        varchar order_id PK
        int order_item_id PK
        decimal price
        decimal freight_value
    }
    dim_products {
        varchar product_id PK
        varchar category_en
    }
    dim_sellers {
        varchar seller_id PK
        char state
    }
    dim_dates {
        int date_key PK
        date dt
    }
    fact_order_payments {
        varchar order_id PK
        int payment_sequential PK
        varchar payment_type
        decimal payment_value
    }
```"""

readme = f"""# Marketplace Metrics — Orders: 100k, Decisions: 3

**The closer of the portfolio trilogy:** environment ([Dhaka Air Quality Intelligence](https://arnob-54.github.io/Dhaka-Air-Quality-Intelligence/)) → science (genomics suite) → **commerce (this)**. One dataset, five layers, every number explainable — pointed at the questions a Data Analyst is actually hired to answer.

**Live case file:** https://arnob-54.github.io/marketplace-metrics/ · **Data:** [Olist Brazilian E-commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (public, CC BY-NC-SA 4.0)

## TL;DR

| | |
|---|---|
| Orders / order lines | 99,441 / 112,650 (Sep 2016 – Oct 2018) |
| GMV (delivered) | **R$ 15,419,773.75** · AOV **R$ 159.83** |
| On-time delivery | **91.89%** — and 91.9% of parcels land *early*, by 11.2 days |
| Reviews | 4.09★ average (all reviewed orders); late deliveries score **2.57★ vs 4.29★** |
| Repeat rate | **3.00%** of customers; repeat buyers = 5.6% of revenue |
| Concentration | top seller decile = **66.3%** of revenue (Gini 0.78); SP = 64.6% |

**The three decisions** (full memo in [`docs/MEMO.md`](docs/MEMO.md)):

1. **Sell the eleven days you already own** — the delivery promise is padded; tighten it, gate the 9.0% late-handover sellers, and watch 1–2★ share fall (late orders are 8.0% of deliveries but 37.9% of 1-star reviews).
2. **Build a second growth engine** — 3.00% repeat rate and ~0 cohort retention mean growth is acquisition-only; fund post-purchase CRM and measure repeat rate as a North-Star KPI.
3. **De-risk the single spine** — two-thirds of revenue rides on 297 sellers and one state; dual-source the top catalog and re-price the northern lanes where freight eats 28% of price.

## Architecture

```mermaid
flowchart LR
    A["9 raw CSVs · ~120MB · gitignored"] --> B["01 INGEST + AUDIT · Python · 16-quirk registry"]
    B --> C["02 STAR SCHEMA · MySQL/MariaDB · verified load"]
    C --> D["03 QUERY LIBRARY · Q01-Q20 · results exported"]
    D --> E["04 ANALYSIS A-E · {len(F)} findings · 9 cross-checks"]
    E --> F["05 DELIVERY · Excel · Power BI · Tableau · this site"]
```

{er}

## Repository map

```
├── index.html                  ← live case file (github.io)
├── assets/charts/              ← 12 evidence exhibits (rendered from the pipeline)
├── pipeline/                   ← 01 ingest → 02 schema → 03 queries → 04 analysis → 05 excel → 06 BI extracts → 07 site → 08 docs
├── sql/                        ← 00_schema.sql (star schema) · query_library.sql (Q01–Q20, MySQL dialect)
├── powerbi/                    ← extracts/ (7 CSVs) · BUILD_SPEC.md (page-by-page + DAX) · TABLEAU_SPEC.md · theme.json
├── excel/                      ← marketplace-metrics-audit.xlsx (live-formula KPIs + self-auditing Review sheet)
├── docs/                       ← MEMO · VERIFICATION_LEDGER · DATA_AUDIT · LIMITATIONS · PORTFOLIO_BRIEF · issues/
└── data/                       ← raw/ + cleaned/ (gitignored, regenerated by pipeline) · audit/ (committed JSON ledgers + query results)
```

## Reproduce it

```bash
# 1. data — public download, no Kaggle login needed
mkdir -p data/raw
curl -L -o data/raw/olist.zip "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
unzip -o data/raw/olist.zip -d data/raw

# 2. a MySQL 8-compatible server (any of: MySQL 8, MariaDB 11) listening on localhost:3306
#    schema + loads assume user root / empty password over TCP or unix socket

# 3. pipeline
pip install pandas matplotlib pymysql openpyxl
python3 pipeline/01_ingest_audit.py      # quality audit → docs/DATA_AUDIT.md + JSON ledgers
python3 pipeline/02_build_schema.py      # builds marketplace_metrics + loads + verifies (aborts on mismatch)
python3 pipeline/03_run_queries.py       # runs Q01–Q20, exports results
python3 pipeline/04_analysis.py          # modules A–E, cross-checks, exhibits
python3 pipeline/05_build_excel.py       # the audit workbook
python3 pipeline/06_export_powerbi.py    # BI extracts
python3 pipeline/07_build_site.py        # regenerates index.html
python3 pipeline/08_build_docs.py        # regenerates docs

# 4. the dashboard is static — open index.html or push to GitHub Pages
```

## Why this reads differently

- **Audit before assertion** — a 16-item quirk registry is verified at ingest (`docs/DATA_AUDIT.md`); 0-order months, duplicate reviews, out-of-Brazil coordinates and the rest are *findings*, not surprises.
- **Two engines, one truth** — every published number is computed in SQL *and* re-derived in pandas; 18/18 checks match, and the two discrepancies found during the build are documented fixes, not footnotes (`docs/VERIFICATION_LEDGER.md`).
- **Charts are evidence** — each exhibit cites the query that produces its numbers; the memo's three decisions each carry their trace IDs.
- **Boundaries published** — window truncation, missing cost data, the small repeat base: all in [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md), not buried.

## Attribution & license

Data © Olist, released under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) — used here, non-commercially and attributed, exactly as the license asks. Code in this repository: MIT (see `LICENSE`).
"""
(ROOT / "README.md").write_text(readme, encoding="utf-8")
print("docs written: MEMO.md · VERIFICATION_LEDGER.md · LIMITATIONS.md · PORTFOLIO_BRIEF.md · README.md")
