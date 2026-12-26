-- 1. Standardise: every timestamp to IST, one spelling per city
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, all_varchar=true);
CREATE OR REPLACE TABLE std AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city)) WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z' THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL '330 minutes'
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS created_ist,
  status, gmv::DOUBLE gmv, discount::DOUBLE discount, delivery_fee::DOUBLE delivery_fee, promo_code,
  promised_minutes::INT promised_minutes, delivered_minutes::DOUBLE delivered_minutes, lower(is_test)='true' AS is_test
FROM raw;
-- 2. One row per order_id (refund rows have their own '-R' id)
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * FROM std;
-- 3. Final tables
CREATE OR REPLACE TABLE orders_clean AS SELECT * FROM dedup WHERE status='DELIVERED' AND NOT is_test;
CREATE OR REPLACE TABLE refunds_clean AS
SELECT r.*, regexp_replace(r.order_id,'-R$','') AS original_order_id FROM dedup r WHERE status='REFUNDED' AND NOT is_test;

-- Answers
SELECT COUNT(*) AS q1_delivered_orders FROM orders_clean;                        -- 316981
SELECT (SELECT COUNT(*) FROM raw) - (SELECT COUNT(*) FROM dedup) AS q10_duplicates; -- 3702
SELECT COUNT(*) AS q11_utc_rows FROM raw WHERE created_at LIKE '%Z';             -- 102224
