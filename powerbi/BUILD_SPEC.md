# Power BI Build Spec — "Marketplace Metrics"

**Goal:** rebuild the project's dashboard natively in Power BI Desktop in ~2–3 hours. Everything below is explicit: files, relationships, DAX (copy-paste ready), page layouts, and the house style. The live HTML dashboard (`index.html`) is the visual reference; this spec is its Power BI twin.

**Expected model checks** — after loading, verify against these numbers (they come from the verification ledger): GMV delivered = **R$ 15,419,773.75** · delivered orders = **96,478** · AOV = **R$ 159.83** · on-time = **91.89%** · repeat rate = **3.00%** · avg review = **4.09**.

---

## 1. Get the data

1. Open Power BI Desktop → **Get data → Text/CSV**.
2. Load the 7 files from `powerbi/extracts/`:
   `dim_customer.csv`, `dim_product.csv`, `dim_seller.csv`, `dim_date.csv`,
   `fact_orders.csv`, `fact_order_items.csv`, `fact_payments.csv`.
3. In each load dialog, choose **Transform Data** (Power Query) and for every column:
   keep detected types for numeric/date columns; make sure
   `purchase_date`, `delivered_at`, `estimated_at` in `fact_orders` are **Date/Time** type.
   No other transforms needed — the extracts are already clean and documented.
4. Apply & close.

**Sanity row counts** (from `data/audit/bi_extract_manifest.json`):
dim_customer 99,441 · dim_product 32,951 · dim_seller 3,095 · dim_date 791 · fact_orders 99,441 · fact_order_items 112,650 · fact_payments 103,886.

## 2. Model relationships (Model view)

| From | To | Cardinality | Cross-filter |
|---|---|---|---|
| `dim_customer[customer_id]` | `fact_orders[customer_id]` | 1 : * | single |
| `fact_orders[order_id]` | `fact_order_items[order_id]` | 1 : * | single |
| `fact_orders[order_id]` | `fact_payments[order_id]` | 1 : * | single |
| `dim_product[product_id]` | `fact_order_items[product_id]` | 1 : * | single |
| `dim_seller[seller_id]` | `fact_order_items[seller_id]` | 1 : * | single |
| `dim_date[date]` | `fact_orders[purchase_date]` | 1 : * | single |

Mark `dim_date` as **official date table** (right-click → Mark as date table → pick `date` column).
Hide all key columns (`customer_id`, `order_id`, `product_id`, `seller_id`) from report view.

## 3. DAX measure library (copy-paste ready)

Create each as a **new measure** (home table: `fact_orders` unless noted):

```dax
GMV Delivered =
CALCULATE ( SUM ( fact_orders[gmv_total] ), fact_orders[order_status] = "delivered" )

Delivered Orders =
CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ), fact_orders[order_status] = "delivered" )

AOV =
DIVIDE ( [GMV Delivered], [Delivered Orders] )

Delivered Buyers =
CALCULATE ( DISTINCTCOUNT ( dim_customer[customer_unique_id] ),
            fact_orders[order_status] = "delivered" )

Repeat Customers =
VAR t = ADDCOLUMNS ( VALUES ( dim_customer[customer_unique_id] ), "@c", [Delivered Orders] )
RETURN COUNTROWS ( FILTER ( t, [@c] > 1 ) )

Repeat Rate % =
DIVIDE ( [Repeat Customers], [Delivered Buyers] )

Repeat Revenue % =
VAR repeatIds =
    FILTER ( VALUES ( dim_customer[customer_unique_id] ), [Delivered Orders] > 1 )
RETURN
    DIVIDE (
        CALCULATE ( [GMV Delivered], dim_customer[customer_unique_id] IN repeatIds ),
        [GMV Delivered]
    )

On-Time % =
DIVIDE (
    CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ),
                fact_orders[order_status] = "delivered",
                fact_orders[delivered_on_time] = "Yes" ),
    CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ),
                fact_orders[order_status] = "delivered",
                NOT ISBLANK ( fact_orders[delivered_at] ),
                NOT ISBLANK ( fact_orders[estimated_at] ) )
)

Avg Review Score =
CALCULATE ( AVERAGE ( fact_orders[review_score] ), fact_orders[order_status] = "delivered" )

Low Score Count =
CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ),
            fact_orders[order_status] = "delivered",
            fact_orders[review_score] <= 2 )

Low-Score Share % =
VAR reviewed =
    CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ),
                fact_orders[order_status] = "delivered",
                NOT ISBLANK ( fact_orders[review_score] ) )
RETURN DIVIDE ( [Low Score Count], reviewed )

Late Orders =
CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ),
            fact_orders[order_status] = "delivered",
            fact_orders[delivered_on_time] = "No" )

Avg Delivery Days =
CALCULATE ( AVERAGE ( fact_orders[delivery_days] ),
            fact_orders[order_status] = "delivered",
            NOT ISBLANK ( fact_orders[delivered_at] ) )

Avg Promise Buffer (Days) =
CALCULATE ( AVERAGEX ( fact_orders,
            DATEDIFF ( fact_orders[delivered_at], fact_orders[estimated_at], DAY ) ),
            fact_orders[order_status] = "delivered",
            NOT ISBLANK ( fact_orders[delivered_at] ) )

Freight Ratio % =
DIVIDE (
    CALCULATE ( SUM ( fact_orders[freight_total] ), fact_orders[order_status] = "delivered" ),
    CALCULATE ( SUM ( fact_orders[price_total] ), fact_orders[order_status] = "delivered" )
)

Paid Value =
CALCULATE ( SUM ( fact_payments[payment_value] ), fact_orders[order_status] = "delivered" )

Credit Card Share % =
DIVIDE ( CALCULATE ( [Paid Value], fact_payments[payment_type] = "credit_card" ), [Paid Value] )

GMV MoM % =
VAR prev =
    CALCULATE ( [GMV Delivered],
                DATEADD ( dim_date[date], -1, MONTH ) )
RETURN DIVIDE ( [GMV Delivered] - prev, prev )

Orders MoM % =
VAR prev =
    CALCULATE ( [Delivered Orders], DATEADD ( dim_date[date], -1, MONTH ) )
RETURN DIVIDE ( [Delivered Orders] - prev, prev )
```

## 4. House style

Import `powerbi/theme.json` (View → Themes → Browse for themes). Rules:

- Palette: paper `#F7F2EA` page background, white visuals, ink `#1B1512` text, **oxblood `#6E1423`** as the single data accent, bronze `#8A6D3B` for the comparison series, warm gray `#8A8378` for context series.
- No gradients, no emoji, no pie charts with >4 slices, no default blue/orange.
- Numbers: `R$ #,##0` for money, `0.0%` for rates, `0.00` for scores. Axis titles off; direct labels on where space allows.

## 5. Pages

### Page 1 — Overview
| Visual | Type | Fields | Notes |
|---|---|---|---|
| KPI band (6 cards) | Card | `[GMV Delivered]` `[Delivered Orders]` `[AOV]` `[On-Time %]` `[Avg Review Score]` `[Repeat Rate %]` | top strip, ink labels, oxblood numbers |
| Revenue trend | Line + column chart | X: `dim_date[yr_month]`; column: `[GMV Delivered]`; line: `[Delivered Orders]` | annotate Nov-2017 peak via a text box callout |
| MoM growth | Line chart | X: `dim_date[yr_month]`; values: `[GMV MoM %]` | cap axis at ±100% |
| Payment mix | Bar (horizontal) | Y: `fact_payments[payment_type]`; X: `[Paid Value]`; labels: `[Credit Card Share %]` on credit_card row | |
| State revenue map/bar | Filled map or bar | `dim_customer[state]`, `[GMV Delivered]` | bar preferred (no map license needed) |

### Page 2 — Delivery operations
| Visual | Type | Fields | Notes |
|---|---|---|---|
| On-time trend | Line chart | X: `dim_date[yr_month]`; Y: `[On-Time %]` | add constant line 91.89% (overall) |
| Actual vs promised by state | Table with two measures | `dim_customer[state]`, `[Avg Delivery Days]`, promise avg via `AVERAGEX(fact_orders, DATEDIFF(purchase_date, estimated_at, DAY))` | sort desc by actual |
| Freight ratio by state | Bar (horizontal, top 12) | `dim_customer[state]`, `[Freight Ratio %]` | conditional color: >20% oxblood, else bronze |
| Promise buffer card | Card | `[Avg Promise Buffer (Days)]` | caption: "91.9% of parcels land before the promise" |

### Page 3 — Reviews & sellers
| Visual | Type | Fields | Notes |
|---|---|---|---|
| Review distribution | Clustered column | X: `fact_orders[review_score]`; Y: order count; legend: `delivered_on_time` | the money chart: late 1–2★ share |
| Lateness impact | Clustered bar | groups: `delivered_on_time`; Y: `[Low-Score Share %]` | |
| Category revenue vs score | Scatter | X: `[Avg Review Score]`; Y: `[GMV Delivered]`; legend/size: `dim_product[category_en]`, item count | annotate office_furniture, audio |
| Seller concentration | Waterfall or cumulative line | `dim_seller[seller_id]` ranked, cumulative `[GMV Delivered]` share; top-N filter | caption: "top decile = 66.3%" |
| Seller states | Bar | `dim_seller[state]`, `[GMV Delivered]` | |

**Cross-filter story:** clicking **late** in any delivery visual should visibly drop review scores on page 3 — that interaction *is* the argument.

## 6. Publish

1. Save as `marketplace-metrics.pbix` in the repo root (keep out of git if >50 MB — commit the spec + screenshots instead).
2. File → Export → export each page as PNG into `powerbi/screenshots/` (create it).
3. Optional: publish to your Power BI workspace and add the link to the README's "Live case file" line.

## 7. Verify before you ship

- [ ] KPI cards match the ledger numbers in the header block (all six).
- [ ] Nov-2017 bar is the tallest on page 1 (Black Friday).
- [ ] Page 3 shows late deliveries dragging 1–2★ share to ~54% vs ~9% on-time.
- [ ] Slicing to SP shows ~64.6% of seller revenue (page 3, seller states).
- [ ] Every visual title states the metric and scope ("Delivered orders only" where relevant).
