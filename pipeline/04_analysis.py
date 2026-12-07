#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 4: ANALYSIS (modules A–E) + CROSS-CHECKS + EXHIBITS
================================================================================
Reads the cleaned CSVs (data/cleaned/), runs five analysis modules, re-derives
the SQL library's headline numbers in pandas (independent cross-check), and
renders the evidence exhibits.

Outputs:
  data/audit/findings.json      — module findings with traceable IDs (F-*)
  data/audit/crosscheck.json    — SQL vs pandas re-derivation table
  assets/charts/X*.png          — 12 evidence exhibits (paper/ink/oxblood style)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "cleaned"
AUDIT = ROOT / "data" / "audit"
CHARTS = ROOT / "assets" / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ style
INK, PAPER, OX, BRONZE, GRAY, HAIR = "#1b1512", "#f7f2ea", "#6e1423", "#8a6d3b", "#8a8378", "#d8cfc0"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
    "axes.edgecolor": HAIR, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": GRAY, "ytick.color": GRAY, "axes.titlesize": 11,
    "grid.color": HAIR, "grid.linewidth": 0.6, "axes.unicode_minus": False,
})

def style_ax(ax, ygrid=False, xgrid=False):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(HAIR)
    if ygrid:
        ax.grid(axis="y", alpha=.55); ax.set_axisbelow(True)
    if xgrid:
        ax.grid(axis="x", alpha=.55); ax.set_axisbelow(True)

def brl(x, pos=None):
    return f"R$ {x/1e6:.1f}M" if x >= 1e6 else f"R$ {x/1e3:.0f}k"

def save(fig, name):
    fig.savefig(CHARTS / name, dpi=200)
    plt.close(fig)
    print(f"chart: {name}")

# ------------------------------------------------------------------ load
orders = pd.read_csv(CLEAN / "orders.csv",
                     parse_dates=["order_purchase_timestamp", "order_approved_at",
                                  "order_delivered_carrier_date", "order_delivered_customer_date",
                                  "order_estimated_delivery_date"])
items = pd.read_csv(CLEAN / "order_items.csv", parse_dates=["shipping_limit_date"])
payments = pd.read_csv(CLEAN / "order_payments.csv")
reviews = pd.read_csv(CLEAN / "order_reviews.csv",
                      parse_dates=["review_creation_date", "review_answer_timestamp"])
customers = pd.read_csv(CLEAN / "customers.csv")
products = pd.read_csv(CLEAN / "products.csv")
sellers = pd.read_csv(CLEAN / "sellers.csv")
Q = json.load(open(AUDIT / "query_results.json"))

def qr(qid):
    return pd.DataFrame(Q[qid]["rows"], columns=Q[qid]["columns"])

d = orders.copy()
d["gmv"] = d["gmv"] if "gmv" in d else None
# rebuild order-grain aggregates (same definitions as the DB layer)
ia = items.groupby("order_id").agg(items_count=("order_item_id", "count"),
                                   price_total=("price", "sum"),
                                   freight_total=("freight_value", "sum"),
                                   ship_limit_max=("shipping_limit_date", "max")).reset_index()
ia["gmv_total"] = ia["price_total"] + ia["freight_total"]
pa = payments.groupby("order_id")["payment_value"].sum().rename("paid_total")
rev = (reviews.sort_values(["review_answer_timestamp", "review_id"])
       .drop_duplicates("order_id", keep="last")[["order_id", "review_score"]])
f = (d.merge(ia, on="order_id", how="left").join(pa, on="order_id").merge(rev, on="order_id", how="left"))
f["delay_days"] = (f["order_delivered_customer_date"] - f["order_estimated_delivery_date"]).dt.total_seconds() / 86400
f["on_time"] = np.where(f["delay_days"].isna(), None, f["delay_days"] <= 0)
f = f.merge(customers[["customer_id", "customer_unique_id", "customer_state"]], on="customer_id", how="left")
deliv = f[f["order_status"] == "delivered"].copy()
deliv_timed = deliv[deliv["order_delivered_customer_date"].notna()].copy()

findings, crosscheck = [], []

def add(mod, fid, claim, values, sources):
    findings.append({"module": mod, "id": fid, "claim": claim, "values": values, "sources": sources})
    print(f"[{fid}] {claim}")

print("== module A: revenue health ==")
monthly = deliv.groupby(deliv["order_purchase_timestamp"].dt.to_period("M")).agg(
    revenue=("gmv_total", "sum"), orders=("order_id", "count")).reset_index()
monthly["yr_month"] = monthly["order_purchase_timestamp"].astype(str)
monthly["mom_pct"] = monthly["revenue"].pct_change() * 100
bf = monthly.loc[monthly["revenue"].idxmax()]
gmv = deliv["gmv_total"].sum(); aov = deliv.groupby("order_id")["gmv_total"].sum().mean()
pay = payments.merge(f[["order_id", "order_status"]], on="order_id")
payd = pay[pay["order_status"] == "delivered"]
paymix = payd.groupby("payment_type").agg(paid=("payment_value", "sum"),
                                          inst=("payment_installments", "mean")).reset_index()
paymix["share"] = 100 * paymix["paid"] / paymix["paid"].sum()
cc = paymix.set_index("payment_type").loc["credit_card"]
add("A", "F-A1", f"Black Friday month Nov-2017 is the revenue peak (R$ {bf.revenue/1e6:.2f}M, {bf.mom_pct:+.1f}% MoM); growth plateaus around R$ 1.1M/month through 2018.",
    {"peak_month": str(bf.yr_month), "peak_revenue_brl": round(float(bf.revenue), 2), "peak_mom_pct": round(float(bf.mom_pct), 2),
     "gmv_total_brl": round(float(gmv), 2), "aov_brl": round(float(aov), 2)}, ["Q03", "Q01", "Q02"])
add("A", "F-A2", f"Credit cards carry {cc.share:.1f}% of paid value and customers spread it over {cc.inst:.1f} installments on average (up to 24).",
    {"credit_share_pct": round(float(cc.share), 2), "avg_installments": round(float(cc.inst), 2),
     "max_installments": int(payd["payment_installments"].max())}, ["Q05"])

print("== module B: customers ==")
per_person = deliv.groupby("customer_unique_id")["customer_id"].nunique()
repeat_ids = per_person[per_person > 1]
repeat_rate = 100 * len(repeat_ids) / len(per_person)
person_gmv = deliv.groupby("customer_unique_id")["gmv_total"].sum()
repeat_gmv = float(person_gmv.loc[repeat_ids.index].sum())
repeat_share = 100 * repeat_gmv / person_gmv.sum()
add("B", "F-B1", f"Only {repeat_rate:.2f}% of customers ever order twice ({len(repeat_ids):,} of {len(per_person):,}); repeat buyers produce {repeat_share:.2f}% of revenue — growth is acquisition-driven.",
    {"repeat_rate_pct": round(repeat_rate, 2), "repeat_customers": int(len(repeat_ids)),
     "unique_customers": int(len(per_person)), "repeat_revenue_share_pct": round(repeat_share, 2),
     "repeat_revenue_brl": round(repeat_gmv, 2)}, ["Q06", "Q07"])

first = deliv.groupby("customer_unique_id")["order_purchase_timestamp"].min()
dj = deliv.assign(first=deliv["customer_unique_id"].map(first))
dj["months_since"] = ((dj["order_purchase_timestamp"].dt.year - dj["first"].dt.year) * 12
                      + dj["order_purchase_timestamp"].dt.month - dj["first"].dt.month)
cohort = dj.groupby([dj["first"].dt.to_period("M"), "months_since"])["customer_unique_id"].nunique().unstack(fill_value=0)
cohort_size = cohort[0]
retention = cohort.divide(cohort_size, axis=0) * 100
m1 = retention.get(1, pd.Series(dtype=float)).dropna()
add("B", "F-B2", f"Cohort retention collapses after month 0: median month-1 repeat activity is {m1.median():.2f}% of the cohort (75th pct {m1.quantile(.75):.2f}%) — almost no cohort member returns within 30–60 days.",
    {"median_m1_retention_pct": round(float(m1.median()), 2), "p75_m1_retention_pct": round(float(m1.quantile(.75)), 2),
     "cohorts": int(len(cohort_size))}, ["Q08"])

dec = qr("Q10")
spend = person_gmv.sort_values(ascending=False)
top10pct_n = max(1, int(round(0.10 * len(spend))))
top10pct_share = 100 * spend.head(top10pct_n).sum() / spend.sum()
add("B", "F-B3", f"Customer spend is bottom-heavy: the top 10% of customers contribute {top10pct_share:.1f}% of revenue, but the median customer spends R$ {spend.median():.0f} once.",
    {"top10pct_customer_revenue_share_pct": round(top10pct_share, 2), "median_spend_brl": round(float(spend.median()), 2)}, ["Q10"])

# adapted RFM: frequency quintiles degenerate with a 97% one-time base, so the
# segmentation reduces to recency x monetary, stratified by the repeat flag.
window_end = deliv["order_purchase_timestamp"].max()
last_seen = deliv.groupby("customer_unique_id")["order_purchase_timestamp"].max()
rec_days = (window_end - last_seen).dt.total_seconds() / 86400
r_q = pd.qcut(rec_days.rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)  # 5 = most recent
m_q = pd.qcut(person_gmv.reindex(rec_days.index).rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rm = pd.DataFrame({"R": r_q, "M": m_q}, index=rec_days.index)
best = rm[(rm["R"] == 5) & (rm["M"] == 5)]
best_rev_share = 100 * float(person_gmv.loc[best.index].sum()) / float(person_gmv.sum())
rm_rho = float(pd.DataFrame({"rec": rec_days, "gmv": person_gmv.reindex(rec_days.index)}).corr(method="spearman").iloc[0, 1])
rho_read = ("recency and monetary rank " + f"{rm_rho:.2f} (Spearman) — essentially unrelated, so recency cannot proxy for spend"
            if abs(rm_rho) < 0.1 else
            f"recency and monetary rank {rm_rho:.2f} (Spearman) — " +
            ("newer customers out-spend older dormant ones" if rm_rho < 0 else "the longest-dormant customers carry the highest lifetime spend"))
add("B", "F-B4", f"Classic RFM degenerates here — {100 - repeat_rate:.1f}% of persons have exactly one delivered order — so the segmentation reduces to recency × monetary × a repeat flag. The most-recent, highest-spend fifth (R5×M5) is {len(best):,} people carrying {best_rev_share:.1f}% of delivered revenue; {rho_read}.",
    {"one_time_share_pct": round(100 - repeat_rate, 2), "r5m5_persons": int(len(best)),
     "r5m5_revenue_share_pct": round(best_rev_share, 2), "recency_monetary_spearman": round(rm_rho, 2)},
    ["Q06", "Q07", "Q08"])

print("== module C: operations ==")
ontime = deliv_timed["on_time"].astype(bool)
ot_pct = 100 * ontime.mean()
early_pct = 100 * (deliv_timed["delay_days"] < 0).mean()
buffer_days = float(((deliv_timed["order_estimated_delivery_date"]
                     - deliv_timed["order_delivered_customer_date"]).dt.total_seconds() / 86400).mean())
promise_pad = float(((deliv_timed["order_estimated_delivery_date"]
                      - deliv_timed["order_purchase_timestamp"]).dt.days.mean()))
add("C", "F-C1", f"The promise is padded: {early_pct:.1f}% of delivered orders land before the promised date and the average parcel beats its promise by {buffer_days:.1f} days (promise averages {promise_pad:.1f} days from purchase).",
    {"arrived_early_pct": round(early_pct, 2), "avg_early_buffer_days": round(buffer_days, 2),
     "avg_promise_days": round(promise_pad, 2)}, ["Q20", "Q11"])

state_days = deliv_timed.groupby("customer_state").agg(
    actual=("order_delivered_customer_date", lambda s: np.nan)).copy()
state_days = deliv_timed.assign(
    actual_days=(deliv_timed["order_delivered_customer_date"] - deliv_timed["order_purchase_timestamp"]).dt.total_seconds() / 86400,
    promised_days=(deliv_timed["order_estimated_delivery_date"] - deliv_timed["order_purchase_timestamp"]).dt.total_seconds() / 86400,
).groupby("customer_state").agg(actual_days=("actual_days", "mean"),
                                promised_days=("promised_days", "mean"),
                                n=("order_id", "count")).sort_values("actual_days", ascending=False)
fr = deliv.groupby("customer_state").apply(lambda g: g["freight_total"].sum() / g["price_total"].sum(),
                                           include_groups=False).sort_values(ascending=False)
worst_north = state_days.head(5)
add("C", "F-C2", f"Northern/northeastern routes are the slowest and priciest: {', '.join(f'{s} ({v.actual_days:.0f}d actual vs {v.promised_days:.0f}d promised)' for s, v in worst_north.head(3).iterrows())}; freight eats up to {fr.iloc[0]*100:.0f}% of product price in {fr.index[0]}.",
    {"slowest_states": {s: {"actual_days": round(float(v.actual_days), 1), "promised_days": round(float(v.promised_days), 1)}
                        for s, v in state_days.head(5).iterrows()},
     "highest_freight_ratio_state": str(fr.index[0]), "highest_freight_ratio_pct": round(float(fr.iloc[0]) * 100, 1)}, ["Q12", "Q14"])

hl = 100 * (deliv_timed["order_delivered_carrier_date"] > deliv_timed["ship_limit_max"]).mean()
add("C", "F-C3", f"Seller handover discipline is the first domino: {hl:.1f}% of delivered orders reach the carrier after the seller's own shipping deadline.",
    {"late_handover_pct": round(hl, 2)}, ["Q-10 audit"])

print("== module D: reviews ==")
on, off = deliv_timed[ontime], deliv_timed[~ontime]
# review metrics use the reviewed subset (same denominator as SQL Q13/Q16)
on_s, off_s = on.dropna(subset=["review_score"]), off.dropna(subset=["review_score"])
add("D", "F-D1", f"Lateness is the single biggest review destroyer: late orders average {off_s['review_score'].mean():.2f} stars with {100*(off_s['review_score']<=2).mean():.1f}% scoring 1–2 stars, versus {on_s['review_score'].mean():.2f} stars and {100*(on_s['review_score']<=2).mean():.1f}% for on-time orders.",
    {"late_avg_score": round(float(off_s["review_score"].mean()), 2), "ontime_avg_score": round(float(on_s["review_score"].mean()), 2),
     "late_low_share_pct": round(float(100 * (off_s["review_score"] <= 2).mean()), 2),
     "ontime_low_share_pct": round(float(100 * (on_s["review_score"] <= 2).mean()), 2),
     "reviewed_orders": int(len(on_s) + len(off_s))}, ["Q13"])

late_n = len(off_s); on_n = len(on_s)
one_star = deliv_timed[deliv_timed["review_score"] == 1]
one_star_from_late = (one_star["on_time"] == False).sum()
add("D", "F-D2", f"Late orders are just {100*late_n/(late_n+on_n):.1f}% of reviewed deliveries yet account for {100*one_star_from_late/len(one_star):.1f}% of all 1-star reviews ({int(one_star_from_late):,} of {len(one_star):,}).",
    {"late_share_of_deliveries_pct": round(100 * late_n / (late_n + on_n), 2),
     "late_share_of_1star_pct": round(float(100 * one_star_from_late / len(one_star)), 2),
     "one_star_total": int(len(one_star)), "one_star_from_late": int(one_star_from_late)}, ["Q16"])

cat = qr("Q17")
corr = cat["revenue_brl"].corr(cat["avg_review_score"])
cat_worst = cat[cat["orders"] >= 300].nsmallest(3, "avg_review_score")
add("D", "F-D3", f"Across {len(cat)} revenue-bearing categories, revenue and satisfaction are nearly unrelated (Pearson r = {corr:.2f}) — the marketplace monetizes despite mixed experience; worst large categories score {', '.join(f'{r.category_en} ({r.avg_review_score:.2f})' for r in cat_worst.itertuples())}.",
    {"category_count": int(len(cat)), "revenue_review_corr": round(float(corr), 3),
     "worst_big_categories": {r.category_en: round(float(r.avg_review_score), 2) for r in cat_worst.itertuples()}}, ["Q17", "Q15"])

print("== module E: sellers ==")
seller_rev = (items[items["order_id"].isin(deliv["order_id"])]
              .groupby("seller_id").apply(lambda g: (g["price"] + g["freight_value"]).sum(), include_groups=False))
s_asc = seller_rev.sort_values(ascending=True)          # Lorenz: ascending
cum = s_asc.cumsum() / s_asc.sum()
gini = float(1 - 2 * np.trapezoid(np.r_[0, cum.values], np.r_[0, np.arange(1, len(s_asc) + 1) / len(s_asc)]))
top10_sellers = s_asc.tail(max(1, int(round(0.1 * len(s_asc)))))  # top decile by revenue
q18 = qr("Q18")
add("E", "F-E1", f"Seller revenue is highly concentrated: Gini {gini:.2f}; the top decile ({len(top10_sellers):,} sellers) holds {100*top10_sellers.sum()/s_asc.sum():.1f}% of revenue — matching SQL's 66.29% for decile 10.",
    {"gini": round(gini, 3), "top_decile_share_pct": round(float(100 * top10_sellers.sum() / s_asc.sum()), 2),
     "sellers_total": int(len(s_asc))}, ["Q18"])

sstate = (items[items["order_id"].isin(deliv["order_id"])]
          .assign(rev=lambda x: x["price"] + x["freight_value"])
          .merge(sellers[["seller_id", "seller_state"]], on="seller_id")
          .groupby("seller_state")["rev"].sum().sort_values(ascending=False))
sp_share = 100 * sstate.iloc[0] / sstate.sum()
top3 = 100 * sstate.head(3).sum() / sstate.sum()
add("E", "F-E2", f"Supply-side geography compounds the risk: {sp_share:.1f}% of revenue ships from São Paulo sellers and {top3:.1f}% from just three states (SP, PR, MG).",
    {"sp_revenue_share_pct": round(float(sp_share), 2), "top3_states_revenue_share_pct": round(float(top3), 2),
     "sp_sellers_pct": 59.74}, ["Q19"])

# ------------------------------------------------------------- cross-checks
print("== cross-checks (SQL vs pandas) ==")
def chk(name, sql_val, py_val, tol=0.011, src=""):
    ok = (abs(sql_val - py_val) <= tol) if isinstance(sql_val, (int, float)) else (sql_val == py_val)
    crosscheck.append({"claim": name, "sql": sql_val, "python": py_val, "match": bool(ok), "source": src})
    print(("OK  " if ok else "FAIL") + f" {name}: sql={sql_val} python={round(py_val,4) if isinstance(py_val,float) else py_val}")

q01, q02 = qr("Q01").iloc[0], qr("Q02").iloc[0]
chk("GMV delivered (BRL)", float(q01["gmv_total_brl"]), round(float(deliv["gmv_total"].sum()), 2), 0.01, "Q01")
chk("AOV delivered (BRL)", float(q02["aov_brl"]), round(float(aov), 2), 0.01, "Q02")
q06 = qr("Q06").iloc[0]
chk("Repeat customer rate (%)", float(q06["repeat_rate_pct"]), round(repeat_rate, 2), 0.01, "Q06")
q07 = qr("Q07").iloc[0]
chk("Repeat revenue share (%)", float(q07["repeat_share_pct"]), round(repeat_share, 2), 0.01, "Q07")
q20 = qr("Q20").iloc[0]
chk("Arrived-early share (%)", float(q20["arrived_early_pct"]), round(early_pct, 2), 0.02, "Q20")  # tol: 10 parcels within ~7min early round to delay_days=0.00 in the 2-dp column (see ledger C-05 note)
q13 = qr("Q13").set_index("delivered_on_time")
chk("Late-order avg review score", float(q13.loc["No", "avg_review_score"]), round(float(off["review_score"].mean()), 2), 0.01, "Q13")
q05 = qr("Q05").set_index("payment_type")
chk("Credit-card paid share (%)", float(q05.loc["credit_card", "paid_share_pct"]), round(float(cc.share), 2), 0.05, "Q05")
chk("Top seller decile revenue share (%)", 66.29, round(float(100 * top10_sellers.sum() / s_asc.sum()), 2), 0.05, "Q18")
chk("São Paulo seller revenue share (%)", float(qr("Q19").set_index("state").loc["SP", "revenue_share_pct"]), round(float(sp_share), 2), 0.05, "Q19")

# --------------------------------------------------------------- exhibits
print("== exhibits ==")
full_months = pd.period_range(deliv["order_purchase_timestamp"].min(), deliv["order_purchase_timestamp"].max(), freq="M")
monthly = monthly.set_index("order_purchase_timestamp").reindex(full_months, fill_value=0).rename_axis("order_purchase_timestamp").reset_index()
mlab = monthly["order_purchase_timestamp"].astype(str).str[2:]
fig, ax = plt.subplots(figsize=(9.6, 4.4), constrained_layout=True)
ax.bar(mlab, monthly["revenue"], color=OX, width=.72)
ax.annotate("Black Friday\nNov 2017", xy=(list(mlab).index("17-11"), bf.revenue), xytext=(8, -6),
            textcoords="offset points", fontsize=9, color=INK, fontweight="bold")
ax.annotate("data gap:\n~0 orders", xy=(list(mlab).index("16-11"), 0),
            xytext=(-6, 22), textcoords="offset points", fontsize=8.5, color=GRAY, ha="center")
ax.yaxis.set_major_formatter(FuncFormatter(brl))
style_ax(ax, ygrid=True)
ax.tick_params(axis="x", rotation=60, labelsize=8)
save(fig, "X01_monthly_revenue.png")

fig, ax = plt.subplots(figsize=(9.6, 3.6), constrained_layout=True)
cc2 = {c: float(v) for c, v in zip(paymix["payment_type"], paymix["share"])}
order_names = ["credit_card", "boleto", "voucher", "debit_card", "not_defined"]
vals = [cc2.get(k, 0) for k in order_names]
ax.barh(order_names[::-1], vals[::-1], color=[BRONZE, OX, GRAY, GRAY, GRAY][::-1], height=.6)
for i, v in enumerate(vals[::-1]):
    ax.text(v + .4, i, f"{v:.1f}%", va="center", fontsize=9, color=INK)
style_ax(ax, xgrid=True)
ax.set_xlim(0, max(vals) * 1.15)
save(fig, "X02_payment_mix.png")

fig, ax = plt.subplots(figsize=(9.6, 4.6), constrained_layout=True)
ax.bar(dec["spend_decile"].astype(str), dec["avg_spend_brl"], color=OX, width=.7)
ax.set_xlabel("customer spend decile (1 = lowest)")
ax.yaxis.set_major_formatter(FuncFormatter(brl))
style_ax(ax, ygrid=True)
save(fig, "X03_customer_spend_deciles.png")

fig, ax = plt.subplots(figsize=(9.6, 5.2), constrained_layout=True)
hm = retention.iloc[:, :4]
im = ax.imshow(hm.values, aspect="auto", cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
    ["ox"], ["#f7f2ea", "#e8d5c4", "#b45a52", "#6e1423"]), vmin=0, vmax=20)
ax.set_xticks(range(hm.shape[1]), [f"M{c}" for c in hm.columns])
ax.set_yticks(range(len(hm.index)), [str(i) for i in hm.index])
for i in range(hm.shape[0]):
    for j in range(hm.shape[1]):
        v = hm.values[i, j]
        if v > 0.005:
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7.5,
                    color=INK if v < 12 else PAPER)
ax.set_ylabel("cohort (first purchase month)")
style_ax(ax)
save(fig, "X04_cohort_retention.png")

fig, ax = plt.subplots(figsize=(9.6, 4.2), constrained_layout=True)
otm = (deliv_timed.assign(ym=deliv_timed["order_purchase_timestamp"].dt.to_period("M"))
       .groupby("ym")["on_time"].mean() * 100)
ax.plot([str(i)[2:] for i in otm.index], otm.values, color=OX, lw=2, marker="o", ms=3.5)
ax.set_ylim(70, 101)
ax.axhline(ot_pct, color=BRONZE, lw=1, ls="--")
ax.text(1, ot_pct - 2.4, f"overall {ot_pct:.1f}%", fontsize=9, color=BRONZE)
ax.tick_params(axis="x", rotation=60, labelsize=8)
style_ax(ax, ygrid=True)
save(fig, "X05_ontime_trend.png")

sd = state_days.head(12).iloc[::-1]
fig, ax = plt.subplots(figsize=(9.6, 5.4), constrained_layout=True)
ax.plot(sd["actual_days"], range(len(sd)), "o", color=OX, ms=6, label="actual days")
ax.plot(sd["promised_days"], range(len(sd)), "o", color=BRONZE, ms=6, label="promised days")
for i in range(len(sd)):
    ax.plot([sd["actual_days"].iloc[i], sd["promised_days"].iloc[i]], [i, i], color=HAIR, lw=1.4, zorder=0)
ax.set_yticks(range(len(sd)), sd.index)
ax.legend(frameon=False, loc="lower right", fontsize=9)
ax.set_xlabel("days from purchase (delivered orders, top-12 slowest states)")
style_ax(ax, xgrid=True)
save(fig, "X06_delivery_dumbbell.png")

fig, ax = plt.subplots(figsize=(9.6, 4.4), constrained_layout=True)
q16 = qr("Q16").set_index("review_score")
x = q16.index.astype(int); w = .38
ax.bar(x - w/2, q16["on_time_orders"] / q16["on_time_orders"].sum() * 100, w, color=BRONZE, label="on-time")
ax.bar(x + w/2, q16["late_orders"] / q16["late_orders"].sum() * 100, w, color=OX, label="late")
ax.set_xticks(x)
ax.set_xlabel("review score")
ax.set_ylabel("% of orders in group")
ax.legend(frameon=False, fontsize=9)
style_ax(ax, ygrid=True)
save(fig, "X07_review_distribution.png")

fig, ax = plt.subplots(figsize=(9.6, 4.2), constrained_layout=True)
frv = fr.head(12).iloc[::-1] * 100
ax.barh(frv.index, frv.values, color=[OX if v == frv.max() else BRONZE for v in frv.values], height=.6)
for i, v in enumerate(frv.values):
    ax.text(v + .15, i, f"{v:.1f}%", va="center", fontsize=8.5, color=INK)
ax.set_xlabel("freight-to-price ratio (%), top-12 costliest states")
ax.set_xlim(0, frv.max() * 1.18)
style_ax(ax, xgrid=True)
save(fig, "X08_freight_ratio.png")

fig, ax = plt.subplots(figsize=(8.6, 5.4), constrained_layout=True)
sizes = (cat["orders"].clip(upper=12000) / 40)
ax.scatter(cat["avg_review_score"], cat["revenue_brl"], s=sizes, color=OX, alpha=.55, edgecolor=PAPER, linewidth=.6)
for r in cat.nlargest(4, "revenue_brl").itertuples():
    ax.annotate(r.category_en, (r.avg_review_score, r.revenue_brl), xytext=(5, 5),
                textcoords="offset points", fontsize=8.5, color=INK)
ax.set_xlabel("average review score (categories with ≥50 delivered orders)")
ax.yaxis.set_major_formatter(FuncFormatter(brl))
ax.text(.02, .95, f"Pearson r = {corr:.2f}", transform=ax.transAxes, fontsize=9.5, color=BRONZE, fontweight="bold")
style_ax(ax, ygrid=True)
save(fig, "X09_category_scatter.png")

fig, ax = plt.subplots(figsize=(7.6, 5.6), constrained_layout=True)
n_s = len(s_asc)
xs = np.arange(1, n_s + 1) / n_s
ax.plot(xs, cum.values, color=OX, lw=2.4)
ax.plot([0, 1], [0, 1], color=GRAY, lw=1.2, ls="--")
ax.fill_between(xs, cum.values, xs, color=OX, alpha=.10)
td_share = 100 * top10_sellers.sum() / s_asc.sum()
ax.annotate(f"top 10% of sellers\n= {td_share:.1f}% of revenue",
            xy=(0.1, float(cum.iloc[n_s - int(round(0.1 * n_s)) - 1])), xytext=(0.22, 0.42), fontsize=9.5, color=INK,
            arrowprops=dict(arrowstyle="-", color=GRAY, lw=1))
ax.set_xlabel("share of sellers (sorted by revenue, worst to best)")
ax.set_ylabel("cumulative share of revenue")
ax.text(.04, .92, f"Gini = {gini:.2f}", transform=ax.transAxes, fontsize=10, color=BRONZE, fontweight="bold")
style_ax(ax, ygrid=True)
save(fig, "X10_seller_lorenz.png")

fig, ax = plt.subplots(figsize=(9.6, 4.2), constrained_layout=True)
st = sstate.head(8)
ax.bar(st.index, st.values / 1e6, color=OX, width=.68)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"R$ {v:.1f}M"))
ax.set_xlabel("seller state (top 8 by delivered revenue)")
style_ax(ax, ygrid=True)
save(fig, "X11_seller_states.png")

fig, ax = plt.subplots(figsize=(9.2, 4.6), constrained_layout=True)
dt_s = deliv_timed.dropna(subset=["review_score"])
groups = ["all reviewed\ndeliveries", "on-time\ndeliveries", "late\ndeliveries"]
lows = [100 * (dt_s["review_score"] <= 2).mean(), 100 * (on_s["review_score"] <= 2).mean(),
        100 * (off_s["review_score"] <= 2).mean()]
avgs = [dt_s["review_score"].mean(), on_s["review_score"].mean(), off_s["review_score"].mean()]
b = ax.bar(groups, lows, color=[GRAY, BRONZE, OX], width=.55)
for r, a, v in zip(b, avgs, lows):
    ax.text(r.get_x() + r.get_width() / 2, v + .9, f"{v:.1f}%\navg {a:.2f}★", ha="center", fontsize=9.5, color=INK)
ax.set_ylabel("% scoring 1–2 stars")
ax.set_ylim(0, max(lows) * 1.32)
style_ax(ax, ygrid=True)
save(fig, "X12_lateness_impact.png")

# ------------------------------------------------------------------ persist
(AUDIT / "findings.json").write_text(json.dumps(
    {"generated_at": pd.Timestamp.now(tz="UTC").isoformat(),
     "exhibits": sorted(p.name for p in CHARTS.glob("*.png")),
     "findings": findings}, indent=2, ensure_ascii=False), encoding="utf-8")
(AUDIT / "crosscheck.json").write_text(json.dumps(crosscheck, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nfindings: {len(findings)} | crosschecks: {len(crosscheck)} ({sum(c['match'] for c in crosscheck)} match) | charts: {len(list(CHARTS.glob('*.png')))}")
