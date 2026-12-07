# Limitations

Published boundaries, not buried ones. This analysis is honest about where it stops — and the data defects behind each stop are itemized in the quirk registry (`docs/DATA_AUDIT.md`).

## 1. The window is truncated at both ends

Orders span **2016-09-04 → 2018-10-17**, with five near-zero months: Sep-2016 (4 orders), Nov-2016 (0), Dec-2016 (1), and the Sep/Oct-2018 tails (16 and 4). Any MoM growth claim that crosses these edges is noise; the analysis therefore makes growth statements only from 2017 onward and annotates the gap in every chart that touches it (audit Q-08, Q-09).

## 2. One marketplace, one country, no cost data

This is a single marketplace in Brazil between 2016 and 2018. There is no cost, margin, CAC, inventory or competitor data — so "revenue" here means GMV (price + freight, seller side), never profit. The three decisions are revenue/operations moves; none of them is a P&L claim. Nothing here transfers unexamined to another market or era.

## 3. The repeat base is small

2,801 people ordered more than once. Point estimates of retention (median month-1 0.46%) are fragile at cohort level; the direction — essentially zero repeat activity — is robust and consistent across every cohort, which is why the claim is stated as a direction with a magnitude attached, not as a precise rate.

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
