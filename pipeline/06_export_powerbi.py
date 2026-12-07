#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 6: POWER BI / TABLEAU EXTRACTS
==========================================================
Exports BI-ready extracts from the marketplace_metrics MySQL schema into
powerbi/extracts/. Row grain preserved (no pre-aggregation) so Power BI's
engine does the aggregating; only unused/identifying columns are dropped.
Writes data/audit/bi_extract_manifest.json with row counts for the ledger.
"""
import json
from pathlib import Path

import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "extracts"
OUT.mkdir(parents=True, exist_ok=True)

EXTRACTS = {
    "dim_customer.csv": """
        SELECT customer_id, customer_unique_id, city, state
        FROM dim_customers""",
    "dim_product.csv": """
        SELECT product_id, category_pt, COALESCE(category_en, 'uncategorized') AS category_en
        FROM dim_products""",
    "dim_seller.csv": """
        SELECT seller_id, city, state FROM dim_sellers""",
    "dim_date.csv": """
        SELECT dt AS date, yr AS year, qtr AS quarter, mo AS month_no,
               month_name, yr_month, dow AS day_of_week_no
        FROM dim_dates""",
    "fact_orders.csv": """
        SELECT order_id, customer_id, order_status,
               DATE(purchase_ts) AS purchase_date,
               delivered_at, estimated_at,
               delivery_days, est_days, delay_days, delivered_on_time, handover_late,
               items_count, price_total, freight_total, gmv_total, review_score
        FROM fact_orders""",
    "fact_order_items.csv": """
        SELECT order_id, order_item_id, product_id, seller_id, price, freight_value
        FROM fact_order_items""",
    "fact_payments.csv": """
        SELECT order_id, payment_type, payment_installments, payment_value
        FROM fact_order_payments""",
}

conn = pymysql.connect(user="root", password="", host="127.0.0.1", port=3306,
                       charset="utf8mb4", database="marketplace_metrics")
manifest = {}
for fname, sql in EXTRACTS.items():
    df = pd.read_sql(sql, conn)
    df.to_csv(OUT / fname, index=False)
    manifest[fname] = len(df)
    print(f"{fname}: {len(df):,} rows ({(OUT / fname).stat().st_size / 1e6:.1f} MB)")
conn.close()
(ROOT / "data" / "audit" / "bi_extract_manifest.json").write_text(
    json.dumps(manifest, indent=2))
print("manifest -> data/audit/bi_extract_manifest.json")
