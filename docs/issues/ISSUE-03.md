---
title: "Schema loader splits DDL on semicolons inside comments"
issue: ISSUE-03
labels: [bug, data-quality]
milestone: M2
status: closed
---

# ISSUE-03: Schema loader splits DDL on semicolons inside comments

**Labels:** bug, data-quality · **Milestone:** M2 · **Status:** CLOSED

## Description

The star-schema header comment contained `;` ('conformed dimensions; geo coords'), producing a comment fragment that failed as SQL (`1064` syntax error).

## Resolution

Closed — strip `--` comment lines before splitting on `;`. Noted as a lesson: never split SQL on a naive delimiter.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
