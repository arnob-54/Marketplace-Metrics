---
title: "Q05 payment mix denominator includes non-delivered orders"
issue: ISSUE-09
labels: [bug, data-quality]
milestone: M3
status: closed
---

# ISSUE-09: Q05 payment mix denominator includes non-delivered orders

**Labels:** bug, data-quality · **Milestone:** M3 · **Status:** CLOSED

## Description

Cross-check failed: SQL 75.59% vs pandas 78.46% for credit-card share. SQL summed delivered payments over an *unfiltered* total.

## Resolution

Closed — denominator subquery filters `order_status='delivered'`; both engines agree at 78.46%. Fix documented in VERIFICATION_LEDGER §1.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
