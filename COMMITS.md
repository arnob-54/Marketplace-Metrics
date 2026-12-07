# COMMITS — push manifest

**You push manually; this file is the map.** Commits are ordered; push top-to-bottom, one commit at a time. Raw/derived data never enters git (`data/raw/`, `data/cleaned/` are gitignored) — the repo carries the ingest script + download command instead, and the small audit ledgers under `data/audit/` that prove what the pipeline produced.

| # | Commit message | Files |
|---|---|---|
| 1 | `chore: repo scaffold, license, gitignore, requirements` | `.gitignore`, `LICENSE`, `requirements.txt` |
| 2 | `feat(data): ingest Olist raw files + 16-quirk audit ledger` | `pipeline/01_ingest_audit.py`, `docs/DATA_AUDIT.md`, `data/audit/audit_summary.json` |
| 3 | `feat(schema): MySQL star schema + verified load` | `sql/00_schema.sql`, `pipeline/02_build_schema.py`, `data/audit/schema_manifest.json` |
| 4 | `feat(queries): business query library Q01–Q20` | `sql/query_library.sql`, `pipeline/03_run_queries.py`, `data/audit/query_results.json`, `data/audit/query_results/` |
| 5 | `feat(analysis): modules A–E, cross-checks, 12 exhibits` | `pipeline/04_analysis.py`, `data/audit/findings.json`, `data/audit/crosscheck.json`, `assets/charts/` |
| 6 | `feat(excel): audit workbook with live Review checks` | `pipeline/05_build_excel.py`, `excel/marketplace-metrics-audit.xlsx` |
| 7 | `feat(powerbi): BI extracts, DAX build spec, Tableau spec` | `pipeline/06_export_powerbi.py`, `powerbi/` |
| 8 | `feat(dashboard): live github.io case file` | `pipeline/07_build_site.py`, `index.html` |
| 9 | `docs: memo, verification ledger, limitations, README, portfolio brief` | `pipeline/08_build_docs.py`, `docs/MEMO.md`, `docs/VERIFICATION_LEDGER.md`, `docs/LIMITATIONS.md`, `docs/PORTFOLIO_BRIEF.md`, `README.md` |
| 10 | `chore: local issue tracker pack + commit manifest` | `docs/issues/`, `COMMITS.md` |

## After the push

1. **GitHub Pages:** repo Settings → Pages → Deploy from branch → `main` → `/ (root)`. The site is `index.html` at the root, so `https://arnob-54.github.io/marketplace-metrics/` goes live within a minute or two.
2. **Build the .pbix** with [`powerbi/BUILD_SPEC.md`](powerbi/BUILD_SPEC.md) (~2–3 h). Export page PNGs into `powerbi/screenshots/` and add a screenshot commit: `feat(powerbi): assembled dashboard screenshots`.
3. **Tableau Public** per [`powerbi/TABLEAU_SPEC.md`](powerbi/TABLEAU_SPEC.md); add the public URL to the README's "Live case file" line and to the portfolio brief's link table.
4. **Hand [`docs/PORTFOLIO_BRIEF.md`](docs/PORTFOLIO_BRIEF.md)** to the agent customizing the portfolio.
