#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 3: RUN QUERY LIBRARY
================================================
Parses sql/query_library.sql into Q01–Q20 sections, executes each against
marketplace_metrics, exports verbatim results to data/audit/query_results/
and a combined query_results.json consumed by the dashboard, verification
ledger and memo.
"""
import json
import re
from pathlib import Path
from decimal import Decimal
from datetime import date, datetime

import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = ROOT / "data" / "audit" / "query_results"
OUTDIR.mkdir(parents=True, exist_ok=True)


def parse(path):
    text = path.read_text()
    parts = re.split(r"--\s*@QUERY\s+(Q\d+)", text)
    out = {}
    for i in range(1, len(parts), 2):
        qid = parts[i]
        body = parts[i + 1]
        # question = the QUESTION comment plus its `--` continuation lines
        qlines, in_q = [], False
        for ln in body.splitlines():
            if re.match(r"\s*--\s*QUESTION:", ln):
                qlines.append(re.sub(r"^\s*--\s*QUESTION:\s*", "", ln))
                in_q = True
            elif in_q and ln.strip().startswith("--") and not re.match(r"\s*--\s*@", ln):
                qlines.append(ln.strip().lstrip("-").strip())
            elif in_q:
                break
        question = " ".join(x for x in qlines if x).strip()
        module = re.search(r"--\s*MODULE\s*([A-E /]+)", body)
        sql = re.sub(r"^--.*$", "", body, flags=re.MULTILINE).strip()
        out[qid] = {"question": question.rstrip("-").strip(),
                    "module": module.group(1).strip() if module else "",
                    "sql": sql}
    return out


def default(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


queries = parse(ROOT / "sql" / "query_library.sql")
conn = pymysql.connect(user="root", password="", host="127.0.0.1", port=3306,
                       charset="utf8mb4", database="marketplace_metrics")
cur = conn.cursor()

results = {}
for qid, spec in queries.items():
    cur.execute(spec["sql"])
    cols = [c[0] for c in cur.description]
    rows = [[default(v) for v in row] for row in cur.fetchall()]
    results[qid] = {"question": spec["question"], "module": spec["module"], "columns": cols, "rows": rows}
    df = pd.DataFrame(rows, columns=cols)
    df.to_csv(OUTDIR / f"{qid}.csv", index=False)
    print(f"{qid}: {len(rows)} rows x {len(cols)} cols | {spec['question'][:60]}")

conn.close()
(ROOT / "data" / "audit" / "query_results.json").write_text(
    json.dumps(results, ensure_ascii=False), encoding="utf-8")
print(f"\n{len(results)} queries exported -> {OUTDIR} + query_results.json")
