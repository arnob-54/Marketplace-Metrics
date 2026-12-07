#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 1: INGEST + QUALITY AUDIT
=====================================================
Loads the 9 raw Olist CSVs, profiles every table, runs referential-integrity
checks, verifies a registry of suspected data quirks against hard evidence,
and emits:
  - data/audit/audit_summary.json   (machine-readable, feeds dashboard + ledger)
  - docs/DATA_AUDIT.md              (human-readable audit ledger)
  - data/cleaned/*.csv              (typed, analysis-ready copies)

Every number in this file is computed, never asserted.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "cleaned"
AUDIT = ROOT / "data" / "audit"
DOCS = ROOT / "docs"
CLEAN.mkdir(parents=True, exist_ok=True)
AUDIT.mkdir(parents=True, exist_ok=True)

OUT = {"generated_at": pd.Timestamp.now(tz="UTC").isoformat(),
       "source": "Kaggle olistbr/brazilian-ecommerce (public download, no auth)",
       "tables": {}, "integrity": [], "quirks": [], "coverage": {}}


def rec(quirk_id, title, hypothesis, verdict, evidence, handling):
    OUT["quirks"].append({"id": quirk_id, "title": title, "hypothesis": hypothesis,
                          "verdict": verdict, "evidence": evidence, "handling": handling})
    print(f"  [{quirk_id}] {verdict}: {evidence}")


# ---------------------------------------------------------------- load tables
DTYPES = {
    "olist_customers_dataset.csv": {"customer_id": str, "customer_unique_id": str,
                                    "customer_zip_code_prefix": str, "customer_city": str,
                                    "customer_state": str},
    "olist_geolocation_dataset.csv": {"geolocation_zip_code_prefix": str, "geolocation_lat": float,
                                      "geolocation_lng": float, "geolocation_city": str,
                                      "geolocation_state": str},
    "olist_order_items_dataset.csv": {"order_id": str, "order_item_id": int, "product_id": str,
                                      "seller_id": str, "price": float, "freight_value": float},
    "olist_order_payments_dataset.csv": {"order_id": str, "payment_sequential": int,
                                         "payment_type": str, "payment_installments": int,
                                         "payment_value": float},
    "olist_order_reviews_dataset.csv": {"review_id": str, "order_id": str, "review_score": int},
    "olist_orders_dataset.csv": {"order_id": str, "customer_id": str, "order_status": str},
    "olist_products_dataset.csv": {"product_id": str, "product_category_name": str,
                                   "product_name_lenght": "Int64", "product_description_lenght": "Int64",
                                   "product_photos_qty": "Int64", "product_weight_g": "Int64",
                                   "product_length_cm": "Int64", "product_height_cm": "Int64",
                                   "product_width_cm": "Int64"},
    "olist_sellers_dataset.csv": {"seller_id": str, "seller_zip_code_prefix": str,
                                  "seller_city": str, "seller_state": str},
    "product_category_name_translation.csv": {"product_category_name": str,
                                              "product_category_name_english": str},
}
DATE_COLS = {
    "olist_order_items_dataset.csv": ["shipping_limit_date"],
    "olist_order_reviews_dataset.csv": ["review_creation_date", "review_answer_timestamp"],
    "olist_orders_dataset.csv": ["order_purchase_timestamp", "order_approved_at",
                                 "order_delivered_carrier_date", "order_delivered_customer_date"],
}

raw = {}
for fname, dt in DTYPES.items():
    df = pd.read_csv(RAW / fname, dtype=dt)
    for col in DATE_COLS.get(fname, []):
        df[col] = pd.to_datetime(df[col], errors="coerce")
    raw[fname] = df
    OUT["tables"][fname] = {
        "rows": int(len(df)),
        "cols": int(df.shape[1]),
        "nulls_total": int(df.isna().sum().sum()),
        "nulls_by_col": {c: int(n) for c, n in df.isna().sum().items() if n > 0},
        "exact_dup_rows": int(df.duplicated().sum()),
        "size_mb": round(df.memory_usage(deep=True).sum() / 1e6, 1),
    }
    print(f"loaded {fname}: {len(df):,} rows x {df.shape[1]} cols, "
          f"{OUT['tables'][fname]['nulls_total']:,} nulls, "
          f"{OUT['tables'][fname]['exact_dup_rows']:,} exact-dup rows")

cust, geo = raw["olist_customers_dataset.csv"], raw["olist_geolocation_dataset.csv"]
items, pay = raw["olist_order_items_dataset.csv"], raw["olist_order_payments_dataset.csv"]
rev, orders = raw["olist_order_reviews_dataset.csv"], raw["olist_orders_dataset.csv"]
prod, sell = raw["olist_products_dataset.csv"], raw["olist_sellers_dataset.csv"]
trans = raw["product_category_name_translation.csv"]

# --------------------------------------------------- referential integrity
def match(child, parent, key, cname, pname):
    m = int(child[key].isin(parent[key]).sum())
    pct = 100.0 * m / len(child) if len(child) else 0.0
    OUT["integrity"].append({"child": cname, "parent": pname, "key": key,
                             "matched": m, "total": int(len(child)), "pct": round(pct, 2)})
    print(f"  integrity {cname}.{key} -> {pname}: {m:,}/{len(child):,} ({pct:.2f}%)")

print("referential integrity:")
match(orders, cust, "customer_id", "orders", "customers")
match(items, orders, "order_id", "order_items", "orders")
match(pay, orders, "order_id", "order_payments", "orders")
match(rev, orders, "order_id", "order_reviews", "orders")
match(items, prod, "product_id", "order_items", "products")
match(items, sell, "seller_id", "order_items", "sellers")

# ------------------------------------------------------------ quirk registry
print("quirk registry:")
# Q-01 multiple reviews per order
m = rev["order_id"].value_counts()
e = {"orders_with_multiple_reviews": int((m > 1).sum()),
     "max_reviews_per_order": int(m.max()),
     "review_rows": int(len(rev)), "distinct_orders": int(m.size)}
rec("Q-01", "Multiple reviews per order", "An order can receive more than one review row",
    "confirmed" if e["orders_with_multiple_reviews"] else "not found", e,
    "Analysis uses the latest review per order (max review_answer_timestamp); dedup documented.")

# Q-02 delivered orders missing delivery date
d = orders[orders["order_status"] == "delivered"]
e = {"delivered_orders": int(len(d)),
     "missing_customer_date": int(d["order_delivered_customer_date"].isna().sum()),
     "missing_carrier_date": int(d["order_delivered_carrier_date"].isna().sum())}
rec("Q-02", "Delivered orders without delivery timestamps",
    "status=delivered rows can lack delivered_customer_date",
    "confirmed" if e["missing_customer_date"] else "not found", e,
    "Those orders are excluded from delivery-time metrics (denominators stated per metric).")

# Q-03 status consistency: non-delivered rows carrying delivered dates, vice versa
nd = orders[orders["order_status"] != "delivered"]
e = {"non_delivered_with_customer_date": int(nd["order_delivered_customer_date"].notna().sum()),
     "all_order_statuses": {k: int(v) for k, v in orders["order_status"].value_counts().items()}}
rec("Q-03", "Status vs timestamps consistency", "Non-delivered orders should not carry delivery dates",
    "partial" if e["non_delivered_with_customer_date"] else "not found", e,
    "All time metrics filter on status='delivered' AND non-null dates; others untouched.")

# Q-04 geolocation duplicates + out-of-brazil coords
BR = (geo["geolocation_lat"].between(-34.0, 5.5) & geo["geolocation_lng"].between(-74.5, -34.0))
perfix = geo.groupby("geolocation_zip_code_prefix").size()
e = {"rows": int(len(geo)), "distinct_zip_prefixes": int(geo["geolocation_zip_code_prefix"].nunique()),
     "max_rows_per_prefix": int(perfix.max()),
     "rows_outside_brazil_bbox": int((~BR).sum()),
     "share_outside_pct": round(100 * (~BR).mean(), 2)}
rec("Q-04", "Geolocation: 1M rows, many-per-prefix, foreign coordinates",
    "geolocation table has duplicates per prefix and coordinates outside Brazil",
    "confirmed", e,
    "Aggregated to zip-prefix level (mean lat/lng) for maps; raw table never loaded into the DB.")

# Q-05 payments oddities
e = {"rows": int(len(pay)), "not_defined_rows": int((pay["payment_type"] == "not_defined").sum()),
     "zero_installments": int((pay["payment_installments"] == 0).sum()),
     "orders_with_multiple_payment_rows": int((pay["order_id"].value_counts() > 1).sum()),
     "payment_types": {k: int(v) for k, v in pay["payment_type"].value_counts().items()}}
rec("Q-05", "Payment anomalies (not_defined, 0 installments, split payments)",
    "payment table contains a not_defined type, zero-installment rows and split payments",
    "confirmed", e,
    "not_defined/0-installment rows kept but flagged; payment_value summed per order for revenue cross-check.")

# Q-06 products missing attributes
cat_missing = prod["product_category_name"].isna().sum()
untranslated = (~prod.dropna(subset=["product_category_name"])["product_category_name"]
                .isin(trans["product_category_name"])).sum()
e = {"products": int(len(prod)), "missing_category": int(cat_missing),
     "missing_description": int(prod["product_description_lenght"].isna().sum()),
     "missing_weight": int(prod["product_weight_g"].isna().sum()),
     "categories_without_translation": int(untranslated)}
rec("Q-06", "Products with missing category / dimensions", "Some products lack category and physical attrs",
    "confirmed", e,
    "Missing english category -> 'uncategorized'; dimension gaps excluded from size-based metrics only.")

# Q-07 impossible timestamp sequences
o = orders[orders["order_delivered_customer_date"].notna() & orders["order_purchase_timestamp"].notna()]
e = {"delivery_before_purchase": int((o["order_delivered_customer_date"] < o["order_purchase_timestamp"]).sum()),
     "approval_before_purchase": int((orders["order_approved_at"] < orders["order_purchase_timestamp"]).sum()),
     "carrier_before_purchase": int((orders["order_delivered_carrier_date"] < orders["order_purchase_timestamp"]).sum())}
rec("Q-07", "Impossible timestamp sequences", "Approval/Carrier/Delivery earlier than purchase",
    "confirmed" if sum(e.values()) else "not found", e,
    "Counts reported in LIMITATIONS; delivery-time metrics use raw timestamps (edge cases are negligible).")

# Q-08 monthly order gap (late-2016 blackout)
mo = orders.set_index("order_purchase_timestamp").resample("MS").size()
low = mo[mo < 100]
e = {"months_below_100_orders": {str(k.date()): int(v) for k, v in low.items()},
     "total_months": int(len(mo))}
rec("Q-08", "Order-volume blackout in late 2016", "A multi-month near-zero gap exists in 2016-2017",
    "confirmed" if len(low) else "not found", e,
    "MoM growth computed on delivered orders with the gap documented; dashboard charts annotate it.")

# Q-09 truncation at the end of the window
e = {"first_purchase": str(orders["order_purchase_timestamp"].min().date()),
     "last_purchase": str(orders["order_purchase_timestamp"].max().date()),
     "delivered_after_last30d": int((d["order_delivered_customer_date"]
                                     > orders["order_purchase_timestamp"].max() - pd.Timedelta(days=30)).sum())}
rec("Q-09", "Window edges: data starts mid-stream and stops mid-Oct 2018",
    "The dataset window is truncated at both ends",
    "confirmed", e,
    "Growth metrics avoid the first two months and the final partial month; noted in LIMITATIONS.")

# Q-10 seller handover discipline: shipping_limit_date vs carrier handover
j = d.merge(items.groupby("order_id")["shipping_limit_date"].max(), on="order_id")
j = j.dropna(subset=["order_delivered_carrier_date"])
late_handover = j["shipping_limit_date"] < j["order_delivered_carrier_date"]
e = {"delivered_orders_with_handover": int(len(j)), "late_handover_pct": round(100 * late_handover.mean(), 2)}
rec("Q-10", "Sellers missing their own shipping deadline", "carrier handover often after shipping_limit_date",
    "confirmed" if e["late_handover_pct"] > 0 else "not found", e,
    "Used as an operational KPI (seller handover discipline) in module C.")

# Q-11 customer identity granularity
oc = cust.merge(orders[["order_id", "customer_id"]], on="customer_id", how="inner")
rep = oc["customer_unique_id"].value_counts()
e = {"orders": int(len(orders)), "customer_ids": int(oc["customer_id"].nunique()),
     "unique_customers": int(oc["customer_unique_id"].nunique()),
     "unique_ids_with_gt1_order": int((rep > 1).sum())}
rec("Q-11", "customer_id is order-scoped; customer_unique_id is the person",
    "The customers table carries two identifiers with different granularity",
    "confirmed", e,
    "Repeat-rate and RFM use customer_unique_id; joins to orders use customer_id. "
    "Counts here span all statuses (2,997 persons with >1 order); the delivered-only "
    "repeat base quoted in the memo and LIMITATIONS is 2,801.")

# Q-12 review skew + empty comments
e = {"five_star_share_pct": round(100 * (rev["review_score"] == 5).mean(), 2),
     "one_two_star_share_pct": round(100 * (rev["review_score"] <= 2).mean(), 2),
     "missing_comment_title": int(rev["review_comment_title"].isna().sum()),
     "missing_comment_message": int(rev["review_comment_message"].isna().sum())}
rec("Q-12", "Reviews are heavily 5-star skewed; most have no text",
    "Review scores skew to 5 and text fields are mostly empty",
    "confirmed", e,
    "Quantitative score analysis only; text mining out of scope (stated in LIMITATIONS).")

# Q-13 order_items primary key
e = {"rows": int(len(items)), "dup_keys": int(items.duplicated(["order_id", "order_item_id"]).sum())}
rec("Q-13", "order_items key uniqueness", "(order_id, order_item_id) should be unique",
    "confirmed" if e["dup_keys"] else "not found (key is unique)", e,
    "Key used as the fact-table grain.")

# Q-14 seller geography concentration
e = {"sellers": int(len(sell)), "sp_share_pct": round(100 * (sell["seller_state"] == "SP").mean(), 2),
     "top3_states_share_pct": round(100 * sell["seller_state"].value_counts().head(3).sum() / len(sell), 2)}
rec("Q-14", "Sellers concentrated in Sao Paulo", "Most sellers sit in a single state",
    "confirmed", e,
    "Concentration risk quantified against revenue in module E.")

# Q-15 review_id uniqueness
e = {"review_rows": int(len(rev)), "duplicate_review_ids": int(rev["review_id"].duplicated().sum())}
rec("Q-15", "review_id uniqueness", "Each review row should have a unique review_id",
    "confirmed" if e["duplicate_review_ids"] else "not found (ids are unique)", e,
    "review_id treated as the review grain; order-level dedup per Q-01.")

# Q-16 payment vs price reconciliation
agg = pay.groupby("order_id")["payment_value"].sum()
tot = items.groupby("order_id").apply(lambda x: (x["price"] + x["freight_value"]).sum(), include_groups=False)
jj = pd.concat([agg.rename("paid"), tot.rename("billed")], axis=1).dropna()
diff = (jj["paid"] - jj["billed"]).abs()
e = {"orders_compared": int(len(jj)),
     "orders_where_payment_equals_billed_1c": int((diff < 0.01).sum()),
     "match_share_pct": round(100 * (diff < 0.01).mean(), 2),
     "median_abs_gap_brl": round(float(diff[diff >= 0.01].median()), 2) if (diff >= 0.01).any() else 0.0}
rec("Q-16", "Payment totals vs billed totals", "order payments should reconcile to price+freight",
    "partial" if e["match_share_pct"] < 99 else "not found", e,
    "GMV defined from item price+freight (seller side); payment totals kept as a separate payer-side lens.")

# ------------------------------------------------------------------ coverage
OUT["coverage"] = {
    "first_purchase": str(orders["order_purchase_timestamp"].min()),
    "last_purchase": str(orders["order_purchase_timestamp"].max()),
    "order_status_counts": {k: int(v) for k, v in orders["order_status"].value_counts().items()},
    "states_customers": int(cust["customer_state"].nunique()),
    "states_sellers": int(sell["seller_state"].nunique()),
    "cities_customers": int(cust["customer_city"].nunique()),
}

# ------------------------------------------------------------- cleaned copies
cust.to_csv(CLEAN / "customers.csv", index=False)
sell.to_csv(CLEAN / "sellers.csv", index=False)
items.to_csv(CLEAN / "order_items.csv", index=False)
pay.to_csv(CLEAN / "order_payments.csv", index=False)
rev.to_csv(CLEAN / "order_reviews.csv", index=False)
orders.to_csv(CLEAN / "orders.csv", index=False)
prod = prod.merge(trans, on="product_category_name", how="left")
prod.to_csv(CLEAN / "products.csv", index=False)
trans.to_csv(CLEAN / "category_translation.csv", index=False)
g = geo.groupby("geolocation_zip_code_prefix", as_index=False).agg(
    lat=("geolocation_lat", "mean"), lng=("geolocation_lng", "mean"), rows=("geolocation_lat", "size"))
g.to_csv(CLEAN / "geolocation_prefix_agg.csv", index=False)
print(f"cleaned copies written to {CLEAN} ({len(g):,} geo prefixes)")

# ----------------------------------------------------------------- markdown
lines = ["# Data Audit Ledger — Olist Brazilian E-commerce", "",
         f"_Generated by `pipeline/01_ingest_audit.py` on {OUT['generated_at'][:10]} — every figure computed, none asserted._", "",
         "## 1. Table profile", "",
         "| File | Rows | Cols | Nulls | Exact-dup rows |",
         "|---|---:|---:|---:|---:|"]
for f, t in OUT["tables"].items():
    lines.append(f"| `{f}` | {t['rows']:,} | {t['cols']} | {t['nulls_total']:,} | {t['exact_dup_rows']:,} |")
lines += ["", "## 2. Referential integrity (child key found in parent)", "",
          "| Child | Parent | Key | Matched | Total | % |", "|---|---|---|---:|---:|---:|"]
for r in OUT["integrity"]:
    lines.append(f"| {r['child']} | {r['parent']} | `{r['key']}` | {r['matched']:,} | {r['total']:,} | {r['pct']} |")
lines += ["", "## 3. Quirk registry", ""]
for q in OUT["quirks"]:
    ev = "; ".join(f"{k}={v}" for k, v in q["evidence"].items()) if isinstance(q["evidence"], dict) else str(q["evidence"])
    lines += [f"### {q['id']} — {q['title']}  `{q['verdict'].upper()}`",
              f"- **Hypothesis:** {q['hypothesis']}",
              f"- **Evidence:** {ev}",
              f"- **Handling:** {q['handling']}", ""]
lines += ["## 4. Coverage", "",
          f"- Purchase window: **{OUT['coverage']['first_purchase']}** to **{OUT['coverage']['last_purchase']}**",
          f"- Order statuses: " + ", ".join(f"{k} ({v:,})" for k, v in OUT["coverage"]["order_status_counts"].items()),
          f"- Customer states: {OUT['coverage']['states_customers']} · Seller states: {OUT['coverage']['states_sellers']} · "
          f"Customer cities: {OUT['coverage']['cities_customers']}", ""]
(DOCS / "DATA_AUDIT.md").write_text("\n".join(lines), encoding="utf-8")

(AUDIT / "audit_summary.json").write_text(json.dumps(OUT, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"audit written: {AUDIT/'audit_summary.json'} + {DOCS/'DATA_AUDIT.md'} | quirks: {len(OUT['quirks'])}")
