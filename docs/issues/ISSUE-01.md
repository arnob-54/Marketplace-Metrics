---
title: "Scaffold repo: structure, gitignore, license, requirements"
issue: ISSUE-01
labels: [enhancement, deliverable]
milestone: M1
status: closed
---

# ISSUE-01: Scaffold repo: structure, gitignore, license, requirements

**Labels:** enhancement, deliverable · **Milestone:** M1 · **Status:** CLOSED

## Description

Set up the deliverable layout (pipeline/, sql/, powerbi/, excel/, docs/, assets/, data/) so raw data stays out of git while audit ledgers stay in.

## Resolution

Closed — `.gitignore` excludes `data/raw/` + `data/cleaned/`; `data/audit/` JSON ledgers are committed as the evidence trail. MIT license with dataset attribution.

## Evidence

- Reproducible from the pipeline in this repo (`pipeline/`) — no numbers were patched by hand.
- Cross-check receipt: `docs/VERIFICATION_LEDGER.md` · quirk registry: `docs/DATA_AUDIT.md`.
