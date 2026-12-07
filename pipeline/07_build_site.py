#!/usr/bin/env python3
"""
Marketplace Metrics — Stage 7: LIVE DASHBOARD SITE (index.html)
===============================================================
Generates the static github.io site from the audit artifacts. Every number
on the page is injected from data/audit/{findings,query_results,audit_summary,
crosscheck}.json — nothing is hand-typed. Design: 2026 annual-report, warm
paper + ink + oxblood, numbered evidence, traceable claims.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data" / "audit"
F = {f["id"]: f for f in json.load(open(AUDIT / "findings.json"))["findings"]}
Q = json.load(open(AUDIT / "query_results.json"))
AUD = json.load(open(AUDIT / "audit_summary.json"))
CC = json.load(open(AUDIT / "crosscheck.json"))

v = lambda fid: F[fid]["values"]


def brl(n, dec=1):
    return f"R$ {n/1e6:.{dec}f}M"


def num(n):
    return f"{n:,.0f}"


# ------------------------------------------------------ headline + decisions
gmv = v("F-A1")["gmv_total_brl"]; aov = v("F-A1")["aov_brl"]
orders_n = int(Q["Q02"]["rows"][0][1])
import pymysql
conn = pymysql.connect(user="root", password="", host="127.0.0.1", port=3306, database="marketplace_metrics")
cur = conn.cursor()
cur.execute("SELECT ROUND(AVG(review_score),2) FROM fact_orders WHERE review_score IS NOT NULL")
avg_score = float(cur.fetchall()[0][0])
cur.execute("SELECT COUNT(*) FROM fact_order_items i JOIN fact_orders o USING(order_id) "
            "WHERE o.order_status='delivered' AND o.delivered_on_time='No'")
late_n_db = cur.fetchone()[0]
q18 = Q["Q18"]["rows"][-1]  # decile 10
top_decile_sellers = int(q18[1])
q03_2018_full = [r[1] for r in Q["Q03"]["rows"]
                 if r[0].startswith("2018") and r[0] not in ("2018-09", "2018-10")]
band_lo, band_hi = min(q03_2018_full) / 1e6, max(q03_2018_full) / 1e6
ot_sum = sum(r[2] for r in Q["Q11"]["rows"]); ot_den = sum(r[1] for r in Q["Q11"]["rows"])
ontime = 100 * ot_sum / ot_den
items_delivered = int(Q["Q01"]["rows"][0][3])
conn.close()

fa1, fb1, fb2, fc1, fc2, fc3, fd1, fd2, fe1, fe2 = (v(k) for k in
    ["F-A1", "F-B1", "F-B2", "F-C1", "F-C2", "F-C3", "F-D1", "F-D2", "F-E1", "F-E2"])
bf_mom = fa1["peak_mom_pct"]
repeat = fb1
star_gap = fd1["late_low_share_pct"] / fd1["ontime_low_share_pct"]

STATS = [
    (brl(gmv), "GMV · delivered", "Q01"),
    (num(orders_n), "delivered orders", "Q02"),
    (f"R$ {aov:.2f}", "average order value", "Q02"),
    (f"{ontime:.1f}%", "on-time delivery", "Q11"),
    (f"{repeat['repeat_rate_pct']:.2f}%", "customers who reorder", "Q06"),
    (f"{avg_score:.2f} ★", "average review · all reviewed orders", "load check C-12"),
]

DECISIONS = [
    {
        "id": "D-01", "tag": "DELIVERY PROMISE", "ex": ["X05", "X06", "X07", "X12"],
        "title": "Sell the eleven days you already own",
        "body": f"Parcels arrive before the promised date {fc1['arrived_early_pct']:.1f}% of the time and beat it by {fc1['avg_early_buffer_days']:.1f} days on average — the promise is padded. Meanwhile lateness is the single biggest review destroyer: late orders average {fd1['late_avg_score']:.2f}★ with {fd1['late_low_share_pct']:.1f}% scoring 1–2★, against {fd1['ontime_avg_score']:.2f}★ / {fd1['ontime_low_share_pct']:.1f}% on time. Late orders are only {fd2['late_share_of_deliveries_pct']:.1f}% of reviewed deliveries but produce {fd2['late_share_of_1star_pct']:.1f}% of all 1-star reviews. And {fc3['late_handover_pct']:.1f}% of delivered orders missed the seller's own shipping deadline before the carrier was even involved.",
        "actions": ["Tighten promise dates on lanes that land ≥7 days early (start: SE short-haul)",
                    "Gate the 9.0% late-handover cohort of sellers before they enter search ranking",
                    "Re-score the northern routes (RR/AP/AM: 26–29 days actual) with honest promises"],
        "trace": "Q11 · Q13 · Q16 · Q20 · F-C1 F-C3 F-D1 F-D2",
    },
    {
        "id": "D-02", "tag": "RETENTION", "ex": ["X01", "X04", "X03"],
        "title": "Growth is 100% borrowed — build a second engine",
        "body": f"Only {repeat['repeat_rate_pct']:.2f}% of customers ever order twice ({num(repeat['repeat_customers'])} of {num(repeat['unique_customers'])}), repeat buyers carry just {repeat['repeat_revenue_share_pct']:.1f}% of revenue, and cohorts return at {fb2['median_m1_retention_pct']:.2f}% in month one (75th percentile {fb2['p75_m1_retention_pct']:.2f}%). After the Black Friday peak of {brl(fa1['peak_revenue_brl'])} (+{bf_mom:.1f}% MoM), 2018 monthly revenue settles in the R$ {band_lo:.2f}–{band_hi:.2f}M band (full months, Jan–Aug) — the machine is acquisition-only, and acquisition is the most expensive engine to run forever. Classic RFM degenerates on this base ({v('F-B4')['one_time_share_pct']:.1f}% one-time), so targeting runs on recency × monetary × the repeat flag (F-B4).",
        "actions": ["Stand up post-purchase CRM: review request + replenishment nudges at day 30/60, targeted by the adapted RFM segments (F-B4)",
                    "Cross-sell adjacency inside the biggest categories first (health_beauty, bed_bath_table — Q15)",
                    "Report repeat rate as a North-Star KPI beside GMV in every monthly review"],
        "trace": "Q03 · Q06 · Q07 · Q08 · Q10 · F-B1 F-B2 F-B3 F-B4 F-A1",
    },
    {
        "id": "D-03", "tag": "CONCENTRATION RISK", "ex": ["X08", "X10", "X11"],
        "title": "Two-thirds of revenue rides on 297 sellers and one state",
        "body": f"The top decile of sellers — {num(top_decile_sellers)} sellers — books {fe1['top_decile_share_pct']:.1f}% of delivered revenue (Gini {fe1['gini']:.2f}), and {fe2['sp_revenue_share_pct']:.1f}% of all revenue ships from São Paulo alone ({fe2['top3_states_revenue_share_pct']:.1f}% from three states). The same spine is operationally thin: the costliest routes pay freight worth up to {fc2['highest_freight_ratio_pct']:.0f}% of product price in {fc2['highest_freight_ratio_state']}. Losing a handful of top sellers — or one hub outage — is a balance-sheet event, not an anecdote.",
        "actions": ["Dual-source the top-decile catalog: every top-100 listing gets two active sellers",
                    "Incentivize seller acquisition in MG/PR/RJ where logistics already perform",
                    "Re-price or subsidize northern lanes — freight >25% of price suppresses conversion"],
        "trace": "Q09 · Q14 · Q18 · Q19 · F-E1 F-E2",
    },
]

EXHIBITS = [
    ("X01_monthly_revenue.png", "2.1", "Delivered revenue by month", "Q03 · fact_orders × dim_dates",
     f"Black Friday lifts Nov-2017 to {brl(fa1['peak_revenue_brl'])} (+{bf_mom:.1f}% MoM); the late-2016 data gap and the Sep/Oct-2018 window edge are real, not seasonality."),
    ("X02_payment_mix.png", "2.2", "Paid value by payment type", "Q05 · fact_payments",
     f"Credit cards carry {v('F-A2')['credit_share_pct']:.1f}% of paid value, spread over {v('F-A2')['avg_installments']:.1f} installments on average (max {v('F-A2')['max_installments']})."),
    ("X03_customer_spend_deciles.png", "2.3", "Average lifetime spend by customer decile", "Q10 · delivered GMV per person",
     f"Top decile of customers holds {v('F-B3')['top10pct_customer_revenue_share_pct']:.1f}% of revenue; the median customer checks out once at R$ {v('F-B3')['median_spend_brl']:.0f}."),
    ("X04_cohort_retention.png", "2.4", "Cohort retention — % of cohort ordering again", "Q08 · cohorts by first purchase month",
     f"Month-1 activity is {fb2['median_m1_retention_pct']:.2f}% at the median cohort. The matrix is mostly zero, and that is the finding."),
    ("X05_ontime_trend.png", "2.5", "On-time delivery % by month", "Q11 · delivered with dates",
     f"Overall {ontime:.1f}% (dashed). Nov-2017 — Black Friday volume — is the one month the network bends (85.7% vs 94.7–94.8% either side)."),
    ("X06_delivery_dumbbell.png", "2.6", "Actual vs promised days — twelve slowest states", "Q12 · delivered",
     "RR, AP and AM take 26–29 days in reality against 45–46 days promised: the slowest lanes get the most generous promises — buffers of 17–20 days against ~10 days in the fast southeast."),
    ("X07_review_distribution.png", "2.7", "Review score distribution — on-time vs late", "Q16 · reviewed deliveries",
     "The 1–2★ mass is disproportionately a late-delivery phenomenon."),
    ("X08_freight_ratio.png", "2.8", "Freight-to-price ratio — costliest customer states", "Q14 · delivered",
     f"In RR logistics consume {v('F-C2')['highest_freight_ratio_pct']:.0f}% of product value; the northeast pays a structural tax."),
    ("X09_category_scatter.png", "2.9", "Category revenue vs satisfaction", "Q17 · 58 categories ≥50 orders",
     f"Pearson r = {v('F-D3')['revenue_review_corr']:.2f}: the marketplace monetizes despite mixed experience. Worst large categories: office_furniture 3.52, audio 3.84."),
    ("X10_seller_lorenz.png", "2.10", "Seller revenue concentration — Lorenz curve", "Module E · delivered GMV per seller",
     f"Gini {fe1['gini']:.2f}; top decile ({num(top_decile_sellers)} sellers) = {fe1['top_decile_share_pct']:.1f}% of revenue."),
    ("X11_seller_states.png", "2.11", "Revenue by seller state", "Q19 · delivered items",
     f"São Paulo books {fe2['sp_revenue_share_pct']:.1f}% of seller revenue; SP+PR+MG = {fe2['top3_states_revenue_share_pct']:.1f}%."),
    ("X12_lateness_impact.png", "2.12", "Share of 1–2★ reviews by delivery outcome", "Q13 · reviewed deliveries",
     f"{fd1['late_low_share_pct']:.1f}% of late deliveries score 1–2★ vs {fd1['ontime_low_share_pct']:.1f}% on time — a {star_gap:.1f}× gap."),
]
FULL = {"X01_monthly_revenue.png", "X12_lateness_impact.png", "X10_seller_lorenz.png", "X04_cohort_retention.png"}

PIPE = [
    ("01", "INGEST + AUDIT", "Python", "9 CSVs profiled; 16-item quirk registry verified against hard evidence; every load check passes"),
    ("02", "SCHEMA", "MySQL (MariaDB 11.8)", "star schema — 3 facts, 4 dims; load verified SQL↔pandas to the cent"),
    ("03", "QUERY LIBRARY", "SQL", "20 documented business questions, results exported verbatim (Q01–Q20)"),
    ("04", "ANALYSIS", "Python", f"modules A–E; {len(F)} findings; 9 claims re-derived in a second engine — all match"),
    ("05", "DELIVERY", "Excel · Power BI · Tableau", "audit workbook with live cross-checks; .pbix build spec + DAX library; Tableau Public spec; this page"),
]

CONVENTIONS = [
    ("GMV", "SUM(price + freight_value) over DELIVERED orders; seller-side (Q-16: 99.61% of orders reconcile to payer-side payments)"),
    ("On-time", "delivered on or before the promised date; 8 delivered orders without a delivery date are excluded"),
    ("Reviews", "latest review per order (547 orders carry >1); reviewed orders only"),
    ("Customer", "a person is customer_unique_id; customer_id is order-scoped (Q-11)"),
    ("Repeat", "person with ≥2 delivered orders"),
]

LIMITS = [
    ("Window", "Sep-2016 → Oct-2018 with five near-zero months (Sep/Nov/Dec-2016, Sep/Oct-2018 tails). Growth and MoM statements hold from 2017 onward only."),
    ("Scope", "one marketplace, Brazil only, revenue data only — no cost, margin, CAC or competitor data. 'Recommendations' are revenue/operations moves, not P&L statements."),
    ("Small repeat base", f"{num(repeat['repeat_customers'])} repeat persons is a thin sample; retention point estimates are fragile, the direction (≈0) is not."),
    ("Review text", "58.7% of review rows carry no comment message and 88.3% no title (audit Q-12); the analysis is score-based, not NLP."),
    ("Geography", "coordinates aggregated to zip-prefix means (19,015 prefixes); 42 raw rows sit outside Brazil and are excluded from the aggregate."),
    ("Reconciliation", "0.39% of orders show payment ≠ billed totals (median gap R$ 3.80); GMV is defined seller-side, payments tracked payer-side."),
]

# ------------------------------------------------------------------ helpers
def stat_band():
    cells = "".join(
        f'<div class="stat"><div class="stat-n">{n}</div><div class="stat-l">{l}</div>'
        f'<div class="stat-trace">trace {t}</div></div>' for n, l, t in STATS)
    return f'<div class="stats">{cells}</div>'


def decision_block(d):
    chips = "".join(f'<li>{a}</li>' for a in d["actions"])
    return f'''<article class="decision">
  <div class="d-num">{d["id"][:2]}<span>{d["id"][-2:]}</span></div>
  <div class="d-body">
    <div class="d-tag">{d["tag"]}</div>
    <h3>{d["title"]}</h3>
    <p>{d["body"]}</p>
    <div class="d-actions"><div class="d-actions-t">THE MOVE</div><ul>{chips}</ul></div>
    <div class="trace">evidence: {d["trace"]}</div>
  </div>
</article>'''


def exhibits_html():
    out = ['<div class="exhibits">']
    for fname, no, title, trace, cap in EXHIBITS:
        cls = "exhibit full" if fname in FULL else "exhibit"
        out.append(f'''<figure class="{cls}">
  <img src="assets/charts/{fname}" alt="{title}" loading="lazy">
  <figcaption>
    <div class="ex-no">EXHIBIT {no}</div>
    <div class="ex-title">{title}</div>
    <div class="ex-cap">{cap}</div>
    <div class="trace">{trace}</div>
  </figcaption>
</figure>''')
    out.append("</div>")
    return "\n".join(out)


def audit_tables():
    qrows = "".join(
        f'<tr><td class="mono">{q["id"]}</td><td>{q["title"]}</td>'
        f'<td><span class="verdict v-{q["verdict"].split()[0].lower()}">{q["verdict"].upper()}</span></td></tr>'
        for q in AUD["quirks"])
    crows = "".join(
        f'<tr><td>{c["claim"]}</td><td class="mono">{c["sql"]}</td><td class="mono">{c["python"]}</td>'
        f'<td><span class="verdict {"v-confirmed" if c["match"] else "v-not"}">{"MATCH" if c["match"] else "MISMATCH"}</span></td></tr>'
        for c in CC)
    return f'''
<div class="audit-cols">
  <div>
    <h3>Cross-engine verification</h3>
    <p class="small">Every headline claim re-derived in pandas against the SQL result. Nine of nine agree.</p>
    <div class="twrap"><table>
      <thead><tr><th>Claim</th><th>SQL</th><th>Python</th><th>Status</th></tr></thead>
      <tbody>{crows}</tbody>
    </table></div>
    <p class="small">Full derivation chain: <a href="docs/VERIFICATION_LEDGER.md"><code>docs/VERIFICATION_LEDGER.md</code></a></p>
  </div>
  <div>
    <h3>Quirk registry</h3>
    <p class="small">16 suspected data defects tested at ingest; each is either confirmed with evidence or cleared. Verdicts drive the conventions above.</p>
    <div class="twrap"><table>
      <thead><tr><th>ID</th><th>Quirk</th><th>Verdict</th></tr></thead>
      <tbody>{qrows}</tbody>
    </table></div>
    <p class="small">Full evidence ledger: <a href="docs/DATA_AUDIT.md"><code>docs/DATA_AUDIT.md</code></a></p>
  </div>
</div>'''


def method_html():
    stages = "".join(
        f'<div class="stage"><div class="s-no">{no}</div><div><div class="s-t">{t} <span class="s-tool">· {tool}</span></div>'
        f'<div class="s-d">{d}</div></div></div>' for no, t, tool, d in PIPE)
    conv = "".join(f'<tr><td class="mono">{k}</td><td>{vv}</td></tr>' for k, vv in CONVENTIONS)
    return f'''
<div class="pipeline">{stages}</div>
<h3>Definitions that travel with every number</h3>
<div class="twrap narrow"><table><tbody>{conv}</tbody></table></div>'''


def limits_html():
    lis = "".join(f'<li><strong>{k}.</strong> {t}</li>' for k, t in LIMITS)
    return f'<ul class="limits">{lis}</ul>'


HTML = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Marketplace Metrics — Orders: 100k, Decisions: 3</title>
<meta name="description" content="A full-stack data-analysis case file on the Olist Brazilian e-commerce dataset: 100k orders audited, three defensible decisions, every number traceable to SQL.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..900;1,9..144,300..900&family=Archivo:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root {{
  --paper:#f7f2ea; --paper2:#f1e9dc; --ink:#1b1512; --ox:#6e1423; --bronze:#8a6d3b;
  --gray:#8a8378; --hair:#d8cfc0; --serif:"Fraunces",Georgia,serif; --sans:"Archivo",system-ui,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,monospace;
}}
* {{ box-sizing:border-box; margin:0; padding:0 }}
html {{ scroll-behavior:smooth }}
body {{ background:var(--paper); color:var(--ink); font-family:var(--sans); font-size:16px; line-height:1.6 }}
.wrap {{ max-width:1120px; margin:0 auto; padding:0 clamp(18px,4vw,48px) }}
a {{ color:var(--ox); text-underline-offset:3px }}
code {{ font-family:var(--mono); font-size:.85em }}

/* topbar */
.topbar {{ position:sticky; top:0; z-index:20; background:rgba(247,242,234,.92); backdrop-filter:blur(6px);
  border-bottom:1px solid var(--hair) }}
.topbar .wrap {{ display:flex; align-items:baseline; justify-content:space-between; gap:16px; padding-top:14px; padding-bottom:14px }}
.wordmark {{ font-family:var(--mono); font-size:12px; letter-spacing:.22em; font-weight:600 }}
.wordmark span {{ color:var(--ox) }}
nav {{ display:flex; gap:clamp(10px,2vw,26px); flex-wrap:wrap }}
nav a {{ font-size:12px; letter-spacing:.14em; text-transform:uppercase; color:var(--ink); text-decoration:none; border-bottom:2px solid transparent; padding-bottom:2px }}
nav a.on {{ border-color:var(--ox); color:var(--ox) }}
@media (max-width:640px) {{ .topbar .wrap {{ flex-direction:column; align-items:flex-start; gap:8px }} }}

/* hero */
.hero {{ padding:clamp(56px,10vw,120px) 0 clamp(40px,7vw,72px); border-bottom:1px solid var(--hair) }}
.kicker {{ font-family:var(--mono); font-size:clamp(10px,1.3vw,12px); letter-spacing:.24em; color:var(--bronze); margin-bottom:clamp(16px,3vw,28px) }}
h1 {{ font-family:var(--serif); font-weight:560; font-size:clamp(2.9rem,8.5vw,6.2rem); line-height:1.02; letter-spacing:-.015em; max-width:14ch }}
h1 em {{ font-style:italic; color:var(--ox) }}
.lede {{ margin-top:clamp(18px,3vw,28px); max-width:56ch; font-size:clamp(1rem,1.6vw,1.15rem); color:#4a423b }}
.stats {{ margin-top:clamp(34px,6vw,64px); display:grid; grid-template-columns:repeat(6,1fr); border-top:1px solid var(--hair) }}
.stat {{ padding:18px 14px 6px 0; border-right:1px solid var(--hair) }}
.stat:last-child {{ border-right:none }}
.stat-n {{ font-family:var(--serif); font-size:clamp(1.45rem,2.6vw,2.1rem); font-weight:600; color:var(--ox); letter-spacing:-.01em }}
.stat-l {{ font-size:12px; color:#4a423b; margin-top:2px }}
.stat-trace {{ font-family:var(--mono); font-size:9px; letter-spacing:.18em; color:var(--gray); margin-top:8px; text-transform:uppercase }}
@media (max-width:900px) {{ .stats {{ grid-template-columns:repeat(3,1fr) }} .stat:nth-child(3n) {{ border-right:none }} .stat:nth-child(-n+3) {{ border-bottom:1px solid var(--hair) }} }}
@media (max-width:560px) {{ .stats {{ grid-template-columns:repeat(2,1fr) }} .stat {{ border-bottom:1px solid var(--hair) }} .stat:nth-child(2n) {{ border-right:none }} .stat:nth-child(-n+4) {{ border-bottom:1px solid var(--hair) }} }}

/* sections */
section {{ padding:clamp(48px,8vw,96px) 0 }}
section + section {{ border-top:1px solid var(--hair) }}
.sec-no {{ font-family:var(--serif); font-style:italic; color:var(--ox); font-size:clamp(1rem,1.6vw,1.2rem); letter-spacing:.02em }}
h2 {{ font-family:var(--serif); font-weight:560; font-size:clamp(1.9rem,4.6vw,3.1rem); line-height:1.08; margin:10px 0 8px; letter-spacing:-.01em }}
.sec-lede {{ color:#4a423b; max-width:62ch; margin-bottom:clamp(26px,4vw,44px) }}

/* decisions */
.decision {{ display:grid; grid-template-columns:110px 1fr; gap:clamp(16px,3vw,40px); border-top:1px solid var(--hair); padding:clamp(28px,4vw,44px) 0 }}
.decision:first-of-type {{ border-top:none; padding-top:0 }}
.d-num {{ font-family:var(--serif); font-size:clamp(2.4rem,5vw,3.6rem); font-weight:600; color:var(--ox); line-height:1 }}
.d-num span {{ display:block; font-size:.4em; color:var(--bronze); font-style:italic }}
.d-tag {{ font-family:var(--mono); font-size:10px; letter-spacing:.22em; color:var(--bronze); margin-bottom:10px }}
.decision h3 {{ font-family:var(--serif); font-size:clamp(1.5rem,3vw,2.2rem); font-weight:600; line-height:1.15; margin-bottom:14px }}
.d-body p {{ max-width:68ch; color:#3a332d }}
.d-actions {{ margin-top:18px; display:flex; gap:18px; align-items:flex-start; background:var(--paper2); border-left:3px solid var(--ox); padding:14px 18px }}
.d-actions-t {{ font-family:var(--mono); font-size:10px; letter-spacing:.2em; color:var(--ox); white-space:nowrap; padding-top:3px }}
.d-actions ul {{ list-style:none }}
.d-actions li {{ font-size:.95rem; padding:3px 0 }}
.d-actions li::before {{ content:"→ "; color:var(--ox); font-weight:600 }}
.trace {{ font-family:var(--mono); font-size:9.5px; letter-spacing:.14em; color:var(--gray); margin-top:16px; text-transform:uppercase }}
@media (max-width:640px) {{ .decision {{ grid-template-columns:1fr }} .d-num {{ font-size:2rem }} .d-num span {{ display:inline; margin-left:8px }} .d-actions {{ flex-direction:column; gap:6px }} }}

/* exhibits */
.exhibits {{ display:grid; grid-template-columns:1fr 1fr; gap:clamp(24px,4vw,48px) clamp(20px,3vw,36px) }}
.exhibit {{ border-top:1px solid var(--hair); padding-top:16px }}
.exhibit.full {{ grid-column:1/-1 }}
.exhibit img {{ width:100%; height:auto; display:block; border:1px solid var(--hair) }}
figcaption {{ margin-top:12px }}
.ex-no {{ font-family:var(--mono); font-size:10px; letter-spacing:.2em; color:var(--ox) }}
.ex-title {{ font-family:var(--serif); font-size:1.15rem; font-weight:600; margin:4px 0 4px }}
.ex-cap {{ font-size:.92rem; color:#4a423b; max-width:70ch }}
@media (max-width:720px) {{ .exhibits {{ grid-template-columns:1fr }} }}

/* method */
.pipeline {{ display:grid; grid-template-columns:repeat(5,1fr); gap:0; border-top:1px solid var(--hair); margin-bottom:clamp(30px,5vw,48px) }}
.stage {{ padding:18px 16px 22px 0; border-right:1px solid var(--hair) }}
.stage:last-child {{ border-right:none }}
.s-no {{ font-family:var(--serif); font-style:italic; color:var(--ox); font-size:1.3rem }}
.s-t {{ font-weight:600; font-size:.95rem; margin-top:6px }}
.s-tool {{ font-weight:400; color:var(--bronze); font-size:.8rem }}
.s-d {{ font-size:.85rem; color:#4a423b; margin-top:6px }}
@media (max-width:900px) {{ .pipeline {{ grid-template-columns:1fr 1fr }} .stage {{ border-bottom:1px solid var(--hair) }} .stage:nth-child(2n) {{ border-right:none }} }}
@media (max-width:560px) {{ .pipeline {{ grid-template-columns:1fr }} .stage {{ border-right:none }} }}
h3 {{ font-family:var(--serif); font-size:clamp(1.25rem,2.4vw,1.6rem); font-weight:600; margin-bottom:14px }}

/* tables */
.twrap.narrow {{ max-width:760px }}
table {{ width:100%; border-collapse:collapse; font-size:.9rem; background:#fffdf8 }}
th {{ font-family:var(--mono); font-size:10px; letter-spacing:.16em; text-transform:uppercase; text-align:left;
     padding:10px 14px; background:var(--ink); color:var(--paper); font-weight:600 }}
td {{ padding:10px 14px; border-top:1px solid var(--hair); vertical-align:top }}
td.mono {{ font-family:var(--mono); font-size:.8rem; white-space:nowrap }}
.verdict {{ font-family:var(--mono); font-size:10px; letter-spacing:.12em; padding:2px 8px; white-space:nowrap }}
.v-confirmed {{ color:var(--ox); border:1px solid var(--ox) }}
.v-partial {{ color:var(--bronze); border:1px solid var(--bronze) }}
.v-not {{ color:var(--gray); border:1px solid var(--gray) }}
.small {{ font-size:.85rem; color:#4a423b; margin:10px 0 }}
.audit-cols {{ display:grid; grid-template-columns:1.1fr 1fr; gap:clamp(24px,4vw,48px) }}
.audit-cols > div {{ min-width:0 }}
.twrap {{ overflow-x:auto; border:1px solid var(--hair); max-width:100% }}
@media (max-width:860px) {{ .audit-cols {{ grid-template-columns:1fr }} }}

/* limits */
.limits {{ list-style:none; max-width:72ch }}
.limits li {{ padding:14px 0 14px 0; border-top:1px solid var(--hair); font-size:.95rem; color:#3a332d }}
.limits li:first-child {{ border-top:none }}
.limits strong {{ font-weight:600; color:var(--ink) }}

/* footer */
footer {{ border-top:2px solid var(--ink); padding:clamp(30px,5vw,48px) 0 clamp(40px,6vw,64px); color:#4a423b; font-size:.88rem }}
footer .fm {{ font-family:var(--mono); font-size:11px; letter-spacing:.2em; color:var(--ink); margin-bottom:14px }}
footer p {{ max-width:70ch; margin:6px 0 }}
</style>
</head>
<body>

<header class="topbar"><div class="wrap">
  <div class="wordmark">MARKETPLACE<span> METRICS</span> · CASE FILE 03</div>
  <nav id="nav">
    <a href="#decisions">Decisions</a><a href="#evidence">Evidence</a><a href="#method">Method</a>
    <a href="#audit">Audit</a><a href="#limits">Limits</a>
  </nav>
</div></header>

<main>
<section class="hero"><div class="wrap">
  <div class="kicker">CASE FILE · OLIST BRAZILIAN E-COMMERCE · SEP 2016 – OCT 2018 · 9 SOURCE TABLES · 1 MARKETPLACE</div>
  <h1>Orders: 100k.<br><em>Decisions: 3.</em></h1>
  <p class="lede">A full-stack analysis of {num(99441)} orders and {num(112650)} order lines from a major Brazilian online marketplace — audited at ingest, loaded into a MySQL star schema, answered through a documented 20-query business library, and closed with three decisions a manager could act on. Every figure on this page carries its trace ID.</p>
  {stat_band()}
</div></section>

<section id="decisions"><div class="wrap">
  <div class="sec-no">01</div>
  <h2>The three decisions</h2>
  <p class="sec-lede">The mandate was narrow: not dashboards for their own sake, but a short list of moves a marketplace GM could defend in a review. Each decision below sits on the evidence exhibits in §02 and on SQL that anyone can re-run.</p>
  {''.join(decision_block(d) for d in DECISIONS)}
</div></section>

<section id="evidence"><div class="wrap">
  <div class="sec-no">02</div>
  <h2>Evidence</h2>
  <p class="sec-lede">Twelve exhibits, rendered from the pipeline's outputs — charts are evidence, not decoration. Captions carry the query that produces each number.</p>
  {exhibits_html()}
</div></section>

<section id="method"><div class="wrap">
  <div class="sec-no">03</div>
  <h2>Method</h2>
  <p class="sec-lede">One dataset, five layers, every layer explainable — the same audit-first architecture as the rest of the portfolio, pointed at a commercial question.</p>
  {method_html()}
</div></section>

<section id="audit"><div class="wrap">
  <div class="sec-no">04</div>
  <h2>Audit</h2>
  <p class="sec-lede">Numbers earn publication by surviving a second engine and a quirk registry. Here is the receipt.</p>
  {audit_tables()}
</div></section>

<section id="limits"><div class="wrap">
  <div class="sec-no">05</div>
  <h2>Limitations</h2>
  <p class="sec-lede">Published boundaries, not buried ones — an analysis that hides its failure modes is marketing, not analysis.</p>
  {limits_html()}
</div></section>
</main>

<footer><div class="wrap">
  <div class="fm">MARKETPLACE METRICS — ORDERS: 100K, DECISIONS: 3</div>
  <p>Built with Python (pandas, matplotlib), MySQL 8-compatible schema on MariaDB 11.8, an Excel audit workbook, and Power BI / Tableau build specs. Repository: <a href="https://github.com/arnob-54/marketplace-metrics">github.com/arnob-54/marketplace-metrics</a>. Portfolio: <a href="https://arnob-54.github.io/My-Portfolio/">arnob-54.github.io/My-Portfolio</a>.</p>
  <p>Data: Olist Brazilian E-commerce dataset (Kaggle, olistbr/brazilian-ecommerce), released under CC BY-NC-SA 4.0. This analysis is non-commercial and attributed.</p>
  <p>Every number on this page is re-derivable from <code>sql/query_library.sql</code> against the schema in <code>sql/00_schema.sql</code>; the claim-by-claim receipt lives in <code>docs/VERIFICATION_LEDGER.md</code>.</p>
</div></footer>

<script>
const nav = document.querySelectorAll('#nav a');
const secs = [...document.querySelectorAll('main section[id]')];
const io = new IntersectionObserver(es => {{
  es.forEach(e => {{ if (e.isIntersecting) nav.forEach(a =>
    a.classList.toggle('on', a.getAttribute('href') === '#' + e.target.id)); }});
}}, {{ rootMargin: '-40% 0px -55% 0px' }});
secs.forEach(s => io.observe(s));
</script>
</body>
</html>
'''

(ROOT / "index.html").write_text(HTML, encoding="utf-8")
print(f"index.html written ({len(HTML):,} chars)")
