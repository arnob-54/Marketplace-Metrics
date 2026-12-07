---
title: "Lorenz curve computed on descending sort → Gini -0.78"
issue: ISSUE-11
labels: [bug, data-quality]
milestone: M3
status: closed
---

# ISSUE-11: Lorenz curve computed on descending sort → Gini -0.78

**Labels:** bug, data-quality · **Milestone:** M3 · **Status:** CLOSED

## Description

Gini formula assumes ascending revenue sort; sorting descending flipped the curve above the diagonal.

## Resolution

Closed — ascending sort for the curve; Gini = **0.78**, top decile 66.3% matches SQL Q18 decile cut.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
