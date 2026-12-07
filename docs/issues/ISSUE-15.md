---
title: "Excel Review sheet: expected constant picked wrong Q01 column; share column summed in totals"
issue: ISSUE-15
labels: [enhancement, deliverable]
milestone: M4
status: closed
---

# ISSUE-15: Excel Review sheet: expected constant picked wrong Q01 column; share column summed in totals

**Labels:** enhancement, deliverable · **Milestone:** M4 · **Status:** CLOSED

## Description

Top-15 share check compared against `delivered_items` (index 3) instead of `gmv_total` (index 2) → 10699.92% expected; State totals row summed the share column (meaningless).

## Resolution

Closed — corrected index; totals row sums orders/customers/revenue only. All 6 Review checks PASS; xlsx QA pipeline (recalc/audit/scan/validate) clean.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
