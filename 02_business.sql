-- Orders since launch, with night/day flag and linked refunds
CREATE OR REPLACE TABLE since AS
SELECT o.*, CASE WHEN hour(o.created_ist) < 4 THEN 'night' ELSE 'day' END AS period,
       COALESCE(r.refund,0) AS refund
FROM orders_clean o
LEFT JOIN (SELECT original_order_id, -SUM(gmv) AS refund FROM refunds_clean GROUP BY 1) r
  ON o.order_id = r.original_order_id
WHERE o.created_ist >= TIMESTAMP '2026-09-28 00:00:00';

-- Q2
SELECT city, ROUND(SUM(gmv)-SUM(refund),2) AS net_gmv FROM since GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT ROUND(100.0*COUNT(*) FILTER (WHERE period='night')/COUNT(*),2) AS night_share_pct FROM since;
-- Q4, Q5, Q9
SELECT period, COUNT(*) AS orders, ROUND(AVG(gmv),2) AS aov,
  ROUND(100.0*AVG((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct,
  ROUND(100.0*SUM(refund)/SUM(gmv),2) AS refund_rate_pct
FROM since GROUP BY period ORDER BY period;
