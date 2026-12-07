# Portfolio Customization Brief — "Marketplace Metrics"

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
- **Live:** https://arnob-54.github.io/Marketplace-Metrics/  · **Repo:** https://github.com/arnob-54/marketplace-metrics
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
