---
title: "Q03 'Invalid use of group function': aggregate inside GROUP BY"
issue: ISSUE-06
labels: [bug, data-quality]
milestone: M2
status: closed
---

# ISSUE-06: Q03 'Invalid use of group function': aggregate inside GROUP BY

**Labels:** bug, data-quality · **Milestone:** M2 · **Status:** CLOSED

## Description

`GROUP BY d.yr_month, MIN(d.dt)` is invalid SQL; MoM window also ordered by the aggregate.

## Resolution

Closed — group by `yr_month` only; `LAG(SUM(gmv_total)) OVER (ORDER BY yr_month)` for MoM growth.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
