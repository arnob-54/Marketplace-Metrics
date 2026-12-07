---
title: "Mobile (375px) horizontal overflow from grid min-width:auto"
issue: ISSUE-14
labels: [bug, data-quality]
milestone: M6
status: closed
---

# ISSUE-14: Mobile (375px) horizontal overflow from grid min-width:auto

**Labels:** bug, data-quality · **Milestone:** M6 · **Status:** CLOSED

## Description

`.audit-cols` grid items with wide tables expanded past the viewport (scrollWidth 462px).

## Resolution

Closed — `min-width:0` on grid children + `max-width:100%` on table wrappers; scrollWidth = 375px, no page-level scroll. Verified in a real browser at 1440px and 375px.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
