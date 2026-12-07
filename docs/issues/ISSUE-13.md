---
title: "Review-share denominators mixed reviewed and unreviewed orders"
issue: ISSUE-13
labels: [bug, data-quality]
milestone: M3
status: closed
---

# ISSUE-13: Review-share denominators mixed reviewed and unreviewed orders

**Labels:** bug, data-quality · **Milestone:** M3 · **Status:** CLOSED

## Description

Pandas low-score share included unreviewed late orders in the base (52.9%) vs SQL Q13's reviewed-only 54.07%.

## Resolution

Closed — all review metrics computed on the reviewed subset; F-D1/F-D2 and exhibit X12 now match SQL exactly.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
