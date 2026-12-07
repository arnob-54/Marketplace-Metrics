---
title: "schema_manifest.json write fails: MySQL DECIMAL not JSON-serializable"
issue: ISSUE-05
labels: [bug, data-quality]
milestone: M2
status: closed
---

# ISSUE-05: schema_manifest.json write fails: MySQL DECIMAL not JSON-serializable

**Labels:** bug, data-quality · **Milestone:** M2 · **Status:** CLOSED

## Description

Verification queries returned `Decimal` values; `json.dump` raised `TypeError` after all loads had succeeded.

## Resolution

Closed — `q()` coerces `Decimal` → float before writing. Manifest now records the three load checks.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
