---
title: "Q07 repeat definition inconsistent with Q06 (all statuses vs delivered)"
issue: ISSUE-10
labels: [bug, data-quality]
milestone: M3
status: closed
---

# ISSUE-10: Q07 repeat definition inconsistent with Q06 (all statuses vs delivered)

**Labels:** bug, data-quality · **Milestone:** M3 · **Status:** CLOSED

## Description

Q07's person-order-count ignored order status (repeat revenue 5.84%) while Q06 counted delivered orders only (5.60%).

## Resolution

Closed — aligned to delivered-only; 5.60% on both engines. Definition is now stated in the query header.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
