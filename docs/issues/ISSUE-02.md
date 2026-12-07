---
title: "Ingest integrity check crashes: label used as column key"
issue: ISSUE-02
labels: [bug, data-quality]
milestone: M1
status: closed
---

# ISSUE-02: Ingest integrity check crashes: label used as column key

**Labels:** bug, data-quality · **Milestone:** M1 · **Status:** CLOSED

## Description

`match()` indexed the parent frame with the reporting label instead of the join column → `KeyError: 'customers'` on the first integrity check.

## Resolution

Closed — index with `parent[key]`; labels are display-only. All 6 referential-integrity checks now run at 100.00% match.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
