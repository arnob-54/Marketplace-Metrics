---
title: "Column-name mismatches between schema DDL and loader (city/state/photos_qty)"
issue: ISSUE-04
labels: [bug, data-quality]
milestone: M2
status: closed
---

# ISSUE-04: Column-name mismatches between schema DDL and loader (city/state/photos_qty)

**Labels:** bug, data-quality · **Milestone:** M2 · **Status:** CLOSED

## Description

Loader emitted `product_photos_qty`/`product_weight_g`/raw city-state names while DDL defined `photos_qty`/`weight_g`/`city`/`state` → three `1054`/`KeyError` failures in sequence.

## Resolution

Closed — single rename map in `02_build_schema.py`; load verification (GMV/rows/avg score) passes SQL↔pandas.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
