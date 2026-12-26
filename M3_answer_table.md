# M3 Answer table

Run order: 01_clean.sql, 02_business.sql, 03_margin.sql (run_all.py does this). Refunds are not deducted in Q6 and Q7.

## Q1. Delivered orders after cleaning
**Answer:** 316981

```sql
SELECT COUNT(*) FROM orders_clean;
```

## Q2. Net GMV by city since launch (INR)
**Answer:** Bengaluru 32123771.74; Mumbai 29164027.49; Gurugram 17017372.66; Hyderabad 16815852.52

```sql
SELECT city, ROUND(SUM(gmv-refund),2) FROM since GROUP BY city ORDER BY 2 DESC;
```

## Q3. Night share of orders (%)
**Answer:** 16.89

```sql
SELECT ROUND(100.0*AVG((period='night')::INT),2) FROM since;
```

## Q4. AOV night and day (INR)
**Answer:** night 475.08; day 575.3

```sql
SELECT period, ROUND(AVG(gmv),2) FROM since GROUP BY period ORDER BY period DESC;
```

## Q5. On-time % night and day
**Answer:** night 80.31; day 66.58

```sql
SELECT period, ROUND(100.0*AVG((delivered_minutes<=promised_minutes)::INT),2) FROM since GROUP BY period ORDER BY period DESC;
```

## Q6. Contribution margin per order (INR)
**Answer:** night -21.52; day 97.17

```sql
SELECT period, ROUND((SUM(order_margin) - CASE WHEN period='night' THEN (SELECT SUM(night_cost) FROM store_cost) ELSE 0 END)/COUNT(*),2) FROM margin GROUP BY period ORDER BY period DESC;
```

## Q7. City with most negative night margin per order
**Answer:** Hyderabad -52.14

```sql
SELECT m.city, ROUND((SUM(order_margin)-ANY_VALUE(night_cost))/COUNT(*),2) FROM margin m JOIN store_cost s ON m.city=s.city WHERE period='night' GROUP BY m.city ORDER BY 2 LIMIT 1;
```

## Q8. Night repeat rate (%)
**Answer:** 85.72

```sql
SELECT ROUND(100.0*AVG((n>=2)::INT),2) FROM (SELECT customer_id, COUNT(*) n FROM since WHERE period='night' GROUP BY 1);
```

## Q9. Refund rate night and day (%)
**Answer:** night 2.72; day 1.81

```sql
SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),2) FROM since GROUP BY period ORDER BY period DESC;
```

## Q10. Duplicate order rows removed
**Answer:** 3702

```sql
SELECT (SELECT COUNT(*) FROM raw)-(SELECT COUNT(*) FROM dedup);
```

## Q11. Raw rows stamped in UTC
**Answer:** 102224

```sql
SELECT COUNT(*) FROM raw WHERE created_at LIKE '%Z';
```

## Q12. Night orders per assigned user and lift (%)
**Answer:** 0.7467 0.6501 14.85

```sql
WITH n AS (SELECT a.experiment_group g, COUNT(*) users, SUM(COALESCE(o.k,0))*1.0/COUNT(*) per_user
 FROM read_csv('experiment_assignment.csv') a LEFT JOIN (SELECT customer_id, COUNT(*) k FROM since WHERE period='night' GROUP BY 1) o USING(customer_id) GROUP BY 1)
SELECT ROUND(t.per_user,4) free_delivery, ROUND(c.per_user,4) control, ROUND(100*(t.per_user/c.per_user-1),2) lift_pct
FROM n t, n c WHERE t.g='free_delivery' AND c.g='control';
```