#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 2: BUILD STAR SCHEMA
================================================
Creates the marketplace_metrics database from sql/00_schema.sql and loads the
cleaned CSVs (data/cleaned/) into star-schema tables. Verifies load integrity
against pandas-side aggregates and writes data/audit/schema_manifest.json.
"""
import json
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "cleaned"
AUDIT = ROOT / "data" / "audit"
MANIFEST = {"loaded": False, "tables": {}, "checks": []}


def connect():
    for kwargs in (dict(host="127.0.0.1", port=3306),
                   dict(unix_socket="/tmp/mysrv/mysql.sock")):
        try:
            return pymysql.connect(user="root", password="", charset="utf8mb4",
                                   autocommit=True, **kwargs)
        except pymysql.err.OperationalError as e:
            print(f"connect via {kwargs} failed: {e}")
    raise SystemExit("could not reach MariaDB")


def nullify(df):
    return df.astype(object).where(pd.notnull(df), None)


def insert(cur, table, cols, df, chunk=5000):
    ph = ",".join(["%s"] * len(cols))
    sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({ph})"
    rows = nullify(df[cols]).itertuples(index=False, name=None)
    total = 0
    buf = []
    for r in rows:
        buf.append(tuple(None if (isinstance(v, float) and np.isnan(v)) else v for v in r))
        total += 1
        if len(buf) >= chunk:
            cur.executemany(sql, buf); buf = []
    if buf:
        cur.executemany(sql, buf)
    return total


conn = connect()
cur = conn.cursor()

# ------------------------------------------------------------------ schema
print("executing sql/00_schema.sql ...")
schema_lines = [l for l in (ROOT / "sql" / "00_schema.sql").read_text().splitlines()
                if not l.strip().startswith("--")]
for stmt in "\n".join(schema_lines).split(";"):
    s = stmt.strip()
    if s:
        cur.execute(s)
cur.execute("USE marketplace_metrics")

# ------------------------------------------------------------------ load
customers = pd.read_csv(CLEAN / "customers.csv", dtype={"customer_zip_code_prefix": str})
geo = pd.read_csv(CLEAN / "geolocation_prefix_agg.csv", dtype={"geolocation_zip_code_prefix": str})
sellers = pd.read_csv(CLEAN / "sellers.csv", dtype={"seller_zip_code_prefix": str})
products = pd.read_csv(CLEAN / "products.csv")
items = pd.read_csv(CLEAN / "order_items.csv", parse_dates=["shipping_limit_date"])
payments = pd.read_csv(CLEAN / "order_payments.csv")
reviews = pd.read_csv(CLEAN / "order_reviews.csv",
                      parse_dates=["review_creation_date", "review_answer_timestamp"])
orders = pd.read_csv(CLEAN / "orders.csv",
                     parse_dates=["order_purchase_timestamp", "order_approved_at",
                                  "order_delivered_carrier_date", "order_delivered_customer_date",
                                  "order_estimated_delivery_date"])

# dims with geo coords (zip-prefix means; Q-04 handling)
glat = dict(zip(geo["geolocation_zip_code_prefix"], geo["lat"]))
glng = dict(zip(geo["geolocation_zip_code_prefix"], geo["lng"]))
dim_c = customers.rename(columns={"customer_zip_code_prefix": "zip_prefix",
                                  "customer_city": "city", "customer_state": "state"})
dim_c["geo_lat"] = dim_c["zip_prefix"].map(glat)
dim_c["geo_lng"] = dim_c["zip_prefix"].map(glng)
dim_s = sellers.rename(columns={"seller_zip_code_prefix": "zip_prefix",
                                "seller_city": "city", "seller_state": "state"})
dim_s["geo_lat"] = dim_s["zip_prefix"].map(glat)
dim_s["geo_lng"] = dim_s["zip_prefix"].map(glng)

prod = products.copy()
prod["category_pt"] = prod["product_category_name"]
prod["category_en"] = prod["product_category_name_english"]
prod["volume_cm3"] = (prod["product_length_cm"].fillna(0) * prod["product_height_cm"].fillna(0)
                      * prod["product_width_cm"].fillna(0)).where(
                          prod[["product_length_cm", "product_height_cm", "product_width_cm"]].notna().all(axis=1))
prod["is_uncategorized"] = prod["category_en"].isna().astype(int)

# dim_dates: full calendar covering the data window
cal = pd.DataFrame({"dt": pd.date_range("2016-09-01", "2018-10-31", freq="D")})
cal["date_key"] = cal["dt"].dt.strftime("%Y%m%d").astype(int)
cal["yr"] = cal["dt"].dt.year
cal["qtr"] = cal["dt"].dt.quarter
cal["mo"] = cal["dt"].dt.month
cal["month_name"] = cal["dt"].dt.strftime("%B")
cal["yr_month"] = cal["dt"].dt.strftime("%Y-%m")
cal["dow"] = cal["dt"].dt.dayofweek + 1
cal["week_of_yr"] = cal["dt"].dt.isocalendar().week.astype(int)

# fact_orders (order grain)
items_agg = items.groupby("order_id").agg(
    items_count=("order_item_id", "count"), price_total=("price", "sum"),
    freight_total=("freight_value", "sum"), ship_limit_max=("shipping_limit_date", "max")).reset_index()
items_agg["gmv_total"] = items_agg["price_total"] + items_agg["freight_total"]
pay_agg = payments.groupby("order_id")["payment_value"].sum().rename("paid_total").reset_index()

# latest review per order (Q-01/Q-15 handling)
rev = reviews.sort_values(["review_answer_timestamp", "review_id"]).drop_duplicates("order_id", keep="last")
rev = rev[["order_id", "review_id", "review_score"]].rename(columns={"review_id": "latest_review_id"})

f = (orders.merge(items_agg, on="order_id", how="left")
           .merge(pay_agg, on="order_id", how="left")
           .merge(rev, on="order_id", how="left"))
f["purchase_date_key"] = f["order_purchase_timestamp"].dt.strftime("%Y%m%d").astype(int)
f["delivery_days"] = (f["order_delivered_customer_date"] - f["order_purchase_timestamp"]).dt.total_seconds() / 86400
f["est_days"] = (f["order_estimated_delivery_date"] - f["order_purchase_timestamp"]).dt.total_seconds() / 86400
f["delay_days"] = (f["order_delivered_customer_date"] - f["order_estimated_delivery_date"]).dt.total_seconds() / 86400
f["delivered_on_time"] = np.select(
    [f["delay_days"].isna(), f["delay_days"] <= 0], ["", "Yes"], default="No").astype(object)
f.loc[f["delay_days"].isna(), "delivered_on_time"] = None
f["handover_late"] = np.select(
    [f["ship_limit_max"].isna() | f["order_delivered_carrier_date"].isna(),
     f["order_delivered_carrier_date"] > f["ship_limit_max"]], ["", "Yes"], default="No").astype(object)
f.loc[f["ship_limit_max"].isna() | f["order_delivered_carrier_date"].isna(), "handover_late"] = None

fact_o = f.rename(columns={
    "order_purchase_timestamp": "purchase_ts", "order_approved_at": "approved_at",
    "order_delivered_carrier_date": "carrier_at", "order_delivered_customer_date": "delivered_at",
    "order_estimated_delivery_date": "estimated_at"})
fact_o["handover_late"] = fact_o["handover_late"].replace("", None)
fact_o["delivered_on_time"] = fact_o["delivered_on_time"].replace("", None)

# load order: dims first, then facts
plan = [
    ("dim_dates", ["date_key", "dt", "yr", "qtr", "mo", "month_name", "yr_month", "dow", "week_of_yr"], cal),
    ("dim_customers", ["customer_id", "customer_unique_id", "zip_prefix", "city", "state", "geo_lat", "geo_lng"], dim_c),
    ("dim_sellers", ["seller_id", "zip_prefix", "city", "state", "geo_lat", "geo_lng"], dim_s),
    ("dim_products", ["product_id", "category_pt", "category_en", "photos_qty", "weight_g",
                      "volume_cm3", "is_uncategorized"],
     prod.rename(columns={"product_photos_qty": "photos_qty", "product_weight_g": "weight_g"})),
    ("fact_orders", ["order_id", "customer_id", "order_status", "purchase_ts", "purchase_date_key", "approved_at",
                     "carrier_at", "delivered_at", "estimated_at", "delivery_days", "est_days", "delay_days",
                     "delivered_on_time", "handover_late", "items_count", "price_total", "freight_total",
                     "gmv_total", "paid_total", "latest_review_id", "review_score"], fact_o),
    ("fact_order_items", ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value",
                          "shipping_limit_date"], items),
    ("fact_order_payments", ["order_id", "payment_sequential", "payment_type", "payment_installments",
                             "payment_value"], payments),
]
for table, cols, df in plan:
    n = insert(cur, table, cols, df)
    MANIFEST["tables"][table] = n
    print(f"loaded {table}: {n:,} rows")

# ---------------------------------------------------------- load verification
def q(sql):
    cur.execute(sql)
    return [[float(v) if isinstance(v, Decimal) else v for v in row] for row in cur.fetchall()]

checks = []
db_gmv = q("SELECT ROUND(SUM(price+freight_value),2) FROM fact_order_items i "
           "JOIN fact_orders o USING(order_id) WHERE o.order_status='delivered'")[0][0]
pd_gmv = round(float(items_agg.merge(f[["order_id", "order_status"]], on="order_id")
                      .query("order_status=='delivered'")["gmv_total"].sum()), 2)
checks.append({"name": "GMV: SQL vs pandas (delivered)", "sql": db_gmv, "pandas": pd_gmv,
               "match": db_gmv == pd_gmv})
db_orders = q("SELECT COUNT(*) FROM fact_orders")[0][0]
checks.append({"name": "fact_orders rows vs raw orders", "sql": db_orders, "pandas": int(len(orders)),
               "match": db_orders == len(orders)})
db_score = q("SELECT ROUND(AVG(review_score),4) FROM fact_orders WHERE review_score IS NOT NULL")[0][0]
pd_score = round(float(f["review_score"].mean()), 4)
checks.append({"name": "avg review score: SQL vs pandas", "sql": float(db_score), "pandas": float(pd_score),
               "match": float(db_score) == float(pd_score)})
for c in checks:
    print(("OK   " if c["match"] else "FAIL ") + f"{c['name']}: sql={c['sql']} pandas={c['pandas']}")
MANIFEST["checks"] = checks
MANIFEST["loaded"] = all(c["match"] for c in checks) and len(checks) == 3
conn.close()
(AUDIT / "schema_manifest.json").write_text(json.dumps(MANIFEST, indent=2, ensure_ascii=False))
print("manifest written:", AUDIT / "schema_manifest.json", "| loaded:", MANIFEST["loaded"])
if not MANIFEST["loaded"]:
    raise SystemExit("load verification FAILED — downstream stages aborted (fix the load and re-run)")
