---
title: "Q08/Q10 window-function restrictions in MariaDB (alias in GROUP BY, reserved word `dec`)"
issue: ISSUE-07
labels: [bug, data-quality]
milestone: M2
status: closed
---

# ISSUE-07: Q08/Q10 window-function restrictions in MariaDB (alias in GROUP BY, reserved word `dec`)

**Labels:** bug, data-quality · **Milestone:** M2 · **Status:** CLOSED

## Description

MariaDB rejects window aliases in GROUP BY (`4015`) and `dec` is a reserved keyword (`1064`).

## Resolution

Closed — wrapped NTILE in a `deciles` CTE; cohort matrix groups by a plain expression. Library is MySQL-8/MariaDB-11 compatible throughout.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
