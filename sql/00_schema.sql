-- ============================================================================
-- Marketplace Metrics — Star Schema (MySQL 8 / MariaDB 11 dialect)
-- File: sql/00_schema.sql     Loaded by: pipeline/02_build_schema.py
-- Grain policy:
--   fact_order_items  : one row per order line (order_id, order_item_id)
--   fact_orders       : one row per order (delivery + revenue + review rollup)
--   fact_order_payments : one row per payment event (order_id, payment_sequential)
--   dim_*             : conformed dimensions; geo coords aggregated to zip prefix
-- Notes:
--   * Geolocation raw table (1M rows) is aggregated to zip-prefix level (Q-04).
--   * Reviews are deduplicated to the latest review per order (Q-01).
--   * GMV is measured seller-side: price + freight from fact_order_items (Q-16).
-- ============================================================================

DROP DATABASE IF EXISTS marketplace_metrics;
CREATE DATABASE marketplace_metrics CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE marketplace_metrics;

-- ---------------------------------------------------------------- dimensions
CREATE TABLE dim_customers (
    customer_id        VARCHAR(64)  NOT NULL,
    customer_unique_id VARCHAR(64)  NOT NULL,
    zip_prefix         VARCHAR(16),
    city               VARCHAR(128),
    state              CHAR(2),
    geo_lat            DECIMAL(9,6),
    geo_lng            DECIMAL(9,6),
    PRIMARY KEY (customer_id),
    KEY ix_cust_unique (customer_unique_id),
    KEY ix_cust_state (state)
) ENGINE=InnoDB;

CREATE TABLE dim_sellers (
    seller_id   VARCHAR(64)  NOT NULL,
    zip_prefix  VARCHAR(16),
    city        VARCHAR(128),
    state       CHAR(2),
    geo_lat     DECIMAL(9,6),
    geo_lng     DECIMAL(9,6),
    PRIMARY KEY (seller_id),
    KEY ix_sell_state (state)
) ENGINE=InnoDB;

CREATE TABLE dim_products (
    product_id            VARCHAR(64) NOT NULL,
    category_pt           VARCHAR(96),
    category_en           VARCHAR(96),
    photos_qty            INT,
    weight_g              INT,
    volume_cm3            INT,
    is_uncategorized      TINYINT(1) NOT NULL DEFAULT 0,
    PRIMARY KEY (product_id),
    KEY ix_prod_cat (category_en)
) ENGINE=InnoDB;

CREATE TABLE dim_dates (
    date_key     INT          NOT NULL,          -- yyyymmdd
    dt           DATE         NOT NULL,
    yr           SMALLINT     NOT NULL,
    qtr          TINYINT      NOT NULL,
    mo           TINYINT      NOT NULL,
    month_name   VARCHAR(12)  NOT NULL,
    yr_month     CHAR(7)      NOT NULL,          -- 'YYYY-MM'
    dow          TINYINT      NOT NULL,          -- 1=Mon ... 7=Sun
    week_of_yr   TINYINT      NOT NULL,
    PRIMARY KEY (date_key),
    KEY ix_dates_ym (yr_month)
) ENGINE=InnoDB;

-- ------------------------------------------------------------------- facts
CREATE TABLE fact_orders (
    order_id           VARCHAR(64)  NOT NULL,
    customer_id        VARCHAR(64)  NOT NULL,
    order_status       VARCHAR(16)  NOT NULL,
    purchase_ts        DATETIME,
    purchase_date_key  INT,
    approved_at        DATETIME,
    carrier_at         DATETIME,
    delivered_at       DATETIME,
    estimated_at       DATETIME,
    delivery_days      DECIMAL(10,2),                -- delivered - purchase
    est_days           DECIMAL(10,2),                -- estimated - purchase
    delay_days         DECIMAL(10,2),                -- delivered - estimated (>0 = late)
    delivered_on_time  VARCHAR(3),                   -- 'Yes' | 'No' | NULL (undelivered)
    handover_late      VARCHAR(3),                   -- carrier handover after seller limit
    items_count        INT,
    price_total        DECIMAL(12,2),
    freight_total      DECIMAL(12,2),
    gmv_total          DECIMAL(12,2),                -- price + freight
    paid_total         DECIMAL(12,2),                -- payer-side sum of payments
    latest_review_id   VARCHAR(64),
    review_score       TINYINT,
    PRIMARY KEY (order_id),
    KEY ix_ord_status (order_status),
    KEY ix_ord_ym (purchase_date_key),
    KEY ix_ord_cust (customer_id),
    KEY ix_ord_ontime (delivered_on_time)
) ENGINE=InnoDB;

CREATE TABLE fact_order_items (
    order_id            VARCHAR(64) NOT NULL,
    order_item_id       INT         NOT NULL,
    product_id          VARCHAR(64) NOT NULL,
    seller_id           VARCHAR(64) NOT NULL,
    price               DECIMAL(10,2) NOT NULL,
    freight_value       DECIMAL(10,2) NOT NULL,
    shipping_limit_date DATETIME,
    PRIMARY KEY (order_id, order_item_id),
    KEY ix_items_prod (product_id),
    KEY ix_items_sell (seller_id)
) ENGINE=InnoDB;

CREATE TABLE fact_order_payments (
    order_id            VARCHAR(64) NOT NULL,
    payment_sequential  INT         NOT NULL,
    payment_type        VARCHAR(16) NOT NULL,
    payment_installments INT        NOT NULL,
    payment_value       DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (order_id, payment_sequential),
    KEY ix_pay_type (payment_type)
) ENGINE=InnoDB;
