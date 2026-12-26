# Run by run_all.py after 01-03. Writes M3_answer_table.md
import duckdb
c=duckdb.connect('zippto.db')
P="(CASE WHEN hour(created_ist)<4 THEN 'night' ELSE 'day' END)"
Q=[
('Delivered orders after cleaning',"SELECT COUNT(*) FROM orders_clean"),
('Net GMV by city since launch (INR)',"SELECT city, ROUND(SUM(gmv-refund),2) FROM since GROUP BY city ORDER BY 2 DESC"),
('Night share of orders (%)',"SELECT ROUND(100.0*AVG((period='night')::INT),2) FROM since"),
('AOV night and day (INR)',"SELECT period, ROUND(AVG(gmv),2) FROM since GROUP BY period ORDER BY period DESC"),
('On-time % night and day',"SELECT period, ROUND(100.0*AVG((delivered_minutes<=promised_minutes)::INT),2) FROM since GROUP BY period ORDER BY period DESC"),
('Contribution margin per order (INR)',"SELECT period, ROUND((SUM(order_margin) - CASE WHEN period='night' THEN (SELECT SUM(night_cost) FROM store_cost) ELSE 0 END)/COUNT(*),2) FROM margin GROUP BY period ORDER BY period DESC"),
('City with most negative night margin per order',"SELECT m.city, ROUND((SUM(order_margin)-ANY_VALUE(night_cost))/COUNT(*),2) FROM margin m JOIN store_cost s ON m.city=s.city WHERE period='night' GROUP BY m.city ORDER BY 2 LIMIT 1"),
('Night repeat rate (%)',"SELECT ROUND(100.0*AVG((n>=2)::INT),2) FROM (SELECT customer_id, COUNT(*) n FROM since WHERE period='night' GROUP BY 1)"),
('Refund rate night and day (%)',"SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),2) FROM since GROUP BY period ORDER BY period DESC"),
('Duplicate order rows removed',"SELECT (SELECT COUNT(*) FROM raw)-(SELECT COUNT(*) FROM dedup)"),
('Raw rows stamped in UTC',"SELECT COUNT(*) FROM raw WHERE created_at LIKE '%Z'"),
('Night orders per assigned user and lift (%)',"""WITH n AS (SELECT a.experiment_group g, COUNT(*) users, SUM(COALESCE(o.k,0))*1.0/COUNT(*) per_user
 FROM read_csv('experiment_assignment.csv') a LEFT JOIN (SELECT customer_id, COUNT(*) k FROM since WHERE period='night' GROUP BY 1) o USING(customer_id) GROUP BY 1)
SELECT ROUND(t.per_user,4) free_delivery, ROUND(c.per_user,4) control, ROUND(100*(t.per_user/c.per_user-1),2) lift_pct
FROM n t, n c WHERE t.g='free_delivery' AND c.g='control'""")]
out=['# M3 Answer table','','Run order: 01_clean.sql, 02_business.sql, 03_margin.sql (run_all.py does this). Refunds are not deducted in Q6 and Q7.']
for i,(t,s) in enumerate(Q,1):
    r=c.execute(s).fetchall(); a='; '.join(' '.join(str(v) for v in x) for x in r)
    print(i,a); out+=['',f'## Q{i}. {t}',f'**Answer:** {a}','','```sql',s+';','```']
open('M3_answer_table.md','w').write('\n'.join(out))
# refund sensitivity of the no-free-delivery scenario
print(c.execute("""select city, avg(refund) from margin join read_csv('experiment_assignment.csv') using(customer_id) where period='night' and experiment_group='control' group by 1""").fetchall())
