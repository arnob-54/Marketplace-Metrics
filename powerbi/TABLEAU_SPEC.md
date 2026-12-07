# Tableau Public Spec — "Marketplace Metrics" (dual-tool line)

Light companion to `powerbi/BUILD_SPEC.md`: same extracts, same story, same palette — one working dashboard published to Tableau Public so the CV can honestly carry both tools.

## 1. Connect (30 min)

1. Tableau Public Desktop (free) → Connect → Text file → `powerbi/extracts/` → add all 7 CSVs.
2. Relationships (Data Source canvas, "Relationship" noodles):
   - `dim_customer.customer_id` ↔ `fact_orders.customer_id`
   - `fact_orders.order_id` ↔ `fact_order_items.order_id` and ↔ `fact_payments.order_id`
   - `dim_product.product_id` ↔ `fact_order_items.product_id`
   - `dim_seller.seller_id` ↔ `fact_order_items.seller_id`
   - `dim_date.date` ↔ `fact_orders.purchase_date`
3. Rename table colors to match grain (fact tables oxblood dot, dims gray) — cosmetic, helps the exam question "which table is your fact?"

## 2. Calculated fields (10)

```
// GMV Delivered
SUM(IF [order_status] = 'delivered' THEN [gmv_total] END)

// Delivered Orders
COUNTD(IF [order_status] = 'delivered' THEN [order_id] END)

// AOV
[GMV Delivered] / [Delivered Orders]

// On-Time %
SUM(INT([delivered_on_time] = 'Yes' AND [order_status] = 'delivered'))
/ SUM(INT([order_status] = 'delivered' AND NOT ISNULL([delivered_at])))

// Avg Review Score
AVG(IF [order_status] = 'delivered' THEN [review_score] END)

// Low-Score Share %
SUM(INT([review_score] <= 2 AND [order_status] = 'delivered'))
/ SUM(INT([order_status] = 'delivered' AND NOT ISNULL([review_score])))

// Freight Ratio %
SUM(IF [order_status] = 'delivered' THEN [freight_total] END)
/ SUM(IF [order_status] = 'delivered' THEN [price_total] END)

// Repeat Rate %  (FIXED at person level)
// Two steps: first the person-level delivered order count, then the share of
// people with more than one. If your Tableau version rejects the cross-table
// FIXED (customer_unique_id lives in dim_customer), add customer_unique_id to
// fact_orders in the extract and repeat.
// Person Delivered Orders  [save as its own calculated field]
{FIXED [customer_unique_id]: SUM(INT([order_status] = 'delivered'))}
// Repeat Rate %
SUM(INT([Person Delivered Orders] > 1)) / COUNTD([customer_unique_id])

// Credit Card Paid Share %
SUM(IF [payment_type] = 'credit_card' AND [order_status] = 'delivered' THEN [payment_value] END)
/ SUM(IF [order_status] = 'delivered' THEN [payment_value] END)
```

## 3. Sheets (4)

| Sheet | Marks/Encodings |
|---|---|
| `S1 Revenue trend` | Columns: `yr_month` (exact date, discrete); Rows: GMV Delivered. Color: oxblood `#6E1423`. Reference line: Nov-2017 annotation. |
| `S2 On-time by month` | Rows: On-Time %; reference band = overall 91.89%. Gray context line, oxblood markers. |
| `S3 Late vs on-time reviews` | Columns: `review_score` (discrete); Rows: % of orders; Color: `delivered_on_time` (oxblood = No, bronze `#8A6D3B` = Yes). **The money chart.** |
| `S4 Seller concentration` | Columns: seller rank (INDEX(), sorted by GMV desc); Rows: RUNNING_SUM(GMV)/TOTAL(GMV). Add 45° reference line. |

## 4. Dashboard (1)

- Name: "Marketplace Metrics — 100k orders, three decisions".
- Layout: S1 + KPI text row (use worksheet text objects for GMV / orders / AOV / on-time / repeat rate), S3 left, S2 right; S4 bottom full width.
- Filter: `dim_customer.state` (single select) applied to all — demonstrate SP = 37.42% of delivered revenue (customer state; seller-state SP is the 64.6% in the memo — different lens, both true).
- Palette: paper `#F7F2EA` background on the dashboard, white zones, ink `#1B1512` text. No default Tableau blue.

## 5. Publish

1. File → Save to Tableau Public → name `marketplace-metrics-100k-orders`.
2. Copy the public URL into the README's "Live case file" line and the portfolio brief.
3. Screenshot the dashboard into `powerbi/screenshots/tableau.png` (same folder as the PBI screenshots — one visual evidence folder).
