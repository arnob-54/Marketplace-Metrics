---
title: "Q06 repeat-customer rate returns 0.00% — customer_id is order-scoped"
issue: ISSUE-08
labels: [bug, data-quality]
milestone: M1
status: closed
---

# ISSUE-08: Q06 repeat-customer rate returns 0.00% — customer_id is order-scoped

**Labels:** bug, data-quality · **Milestone:** M1 · **Status:** CLOSED

## Description

Counting repeats per `customer_id` finds nothing because every order of the same person carries a **fresh** `customer_id`; the person key is `customer_unique_id` (audit Q-11).

## Resolution

Closed — Q06 counts DISTINCT customer_id per customer_unique_id (delivered only): **3.00%** (2,801 / 93,358). This one-line scoping mistake would have flipped a business conclusion — kept as interview talking point #1.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
