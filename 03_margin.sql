-- Run after 01 and 02 (needs table 'since'). Costs from cost_sheet.json
CREATE OR REPLACE TABLE rider AS SELECT * FROM read_csv('cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('stores.csv');
CREATE OR REPLACE TABLE margin AS
SELECT s.*, 0.22*(s.gmv-s.discount) + s.delivery_fee - r.rider_cost_per_order - 7 AS order_margin
FROM since s LEFT JOIN rider r ON hour(s.created_ist)=r.hour;
-- Night store cost: every night-enabled store x every night since launch (empty nights included)
CREATE OR REPLACE TABLE store_cost AS
SELECT city, 2300.0 * COUNT(*) * (SELECT date_diff('day', DATE '2026-09-28', MAX(created_ist)::DATE)+1 FROM since) AS night_cost
FROM stores WHERE night_enabled GROUP BY city;

-- Q6
SELECT period, ROUND((SUM(order_margin) - CASE WHEN period='night' THEN (SELECT SUM(night_cost) FROM store_cost) ELSE 0 END)/COUNT(*),2) AS margin_per_order
FROM margin GROUP BY period ORDER BY period;
-- Q7
SELECT m.city, COUNT(*) AS night_orders, ROUND((SUM(order_margin)-ANY_VALUE(night_cost))/COUNT(*),2) AS margin_per_night_order
FROM margin m JOIN store_cost c ON m.city=c.city WHERE period='night' GROUP BY m.city ORDER BY margin_per_night_order;
