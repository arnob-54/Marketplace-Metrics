---
title: "X01 annotation crashed on the zero-order month missing from the groupby"
issue: ISSUE-12
labels: [bug, data-quality]
milestone: M3
status: closed
---

# ISSUE-12: X01 annotation crashed on the zero-order month missing from the groupby

**Labels:** bug, data-quality · **Milestone:** M3 · **Status:** CLOSED

## Description

Nov-2016 (0 orders) never appears in a delivered-only groupby, so the 'data gap' annotation raised `ValueError`.

## Resolution

Closed — reindex monthly series over the full calendar with `fill_value=0`; the gap now renders as a real zero bar (honest charting).

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
