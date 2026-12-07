# MEMO — Three Decisions from 100k Orders

**To:** GM, Marketplace  ·  **From:** Data Analysis  ·  **Re:** What to do next, with receipts
**Basis:** 96,478 delivered orders, Sep-2016 → Oct-2018, Olist marketplace. GMV 15,419,773.75 BRL. Full derivation chain in `docs/VERIFICATION_LEDGER.md`.

---

## D-01 · Sell the eleven days you already own (delivery promise)

**The case.** Parcels land before the promised date **91.9%** of the time, beating it by **11.2 days** on average. The promise is padded. Meanwhile lateness is the only variable that moves reviews at scale: late orders average **2.57★** (54.1% score 1–2★) vs **4.29★** (9.2%) on time. Late orders are **8.0%** of reviewed deliveries but **37.9%** of 1-star reviews. Root cause starts upstream: **9.0%** of delivered orders reached the carrier after the seller's own shipping deadline.

**Do:** tighten promise dates on lanes that land ≥7 days early; gate late-handover sellers out of search ranking until clean; re-score northern routes (RR/AP/AM, 26–29 days actual) with honest promises.

**Measure:** on-time % (baseline 91.9%), share of 1–2★ (baseline 54.1% of late deliveries), review-weighted GMV.

## D-02 · Growth is 100% borrowed — build a second engine (retention)

**The case.** Only **3.00%** of customers ever order twice (2,801 of 93,358 people); repeat buyers carry **5.6%** of revenue; cohort month-1 activity is **0.46%** at the median. After the Black-Friday peak (R$ 1,153,364, +53.5% MoM), 2018 monthly revenue settles in the R$ 0.97–1.13M band (full months, Jan–Aug; no month ever reclaims the peak). The machine is acquisition-only.

**Do:** post-purchase CRM (review request + replenishment nudges at day 30/60, targeted by the adapted RFM segments — F-B4); cross-sell adjacency inside the biggest categories first; report repeat rate as a North-Star KPI beside GMV.

**Measure:** repeat rate (baseline 3.00%), repeat revenue share (baseline 5.6%), 90-day cohort retention.

## D-03 · De-risk the single spine (concentration)

**The case.** The top decile of sellers — **297 sellers** — books **66.3%** of delivered revenue (Gini **0.78**). **64.6%** of revenue ships from São Paulo; three states carry **81.5%**. The same spine is operationally thin: freight eats up to **28%** of product price on the costliest routes.

**Do:** dual-source the top-100 listings (two active sellers each); incentivize seller acquisition in MG/PR/RJ; re-price or subsidize northern lanes where freight >25% of price.

**Measure:** revenue share of top seller decile (baseline 66.3%), SP revenue share (baseline 64.6%), freight ratio by lane.

---

*Every number above is re-derivable from `sql/query_library.sql` (Q01–Q20) against the schema in `sql/00_schema.sql`. Boundaries and known data defects: `docs/LIMITATIONS.md`.*
