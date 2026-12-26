# Run after run_all.py: builds data.parquet for the dashboard
import duckdb
duckdb.connect('zippto.db').execute("""COPY (
with t as (select o.*, hour(created_ist) h, created_ist::date d from orders_clean o),
n as (select *, count(*) over(partition by store_id,d,h<4) k from t)
select customer_id, store_id, city, date_diff('day',date '2026-08-03',d)//7+1 as week, h as hour,
 case when e.experiment_group='free_delivery' then 'Free delivery' else 'Control' end grp,
 (delivered_minutes<=promised_minutes)::int on_time, gmv,
 0.22*(gmv-discount)+delivery_fee-r.rider_cost_per_order-7-case when h<4 then 2300.0/k else 0 end margin
from n join read_csv('cost_rider_by_hour.csv') r on n.h=r.hour
join read_csv('experiment_assignment.csv') e using(customer_id)
) TO 'data.parquet' (FORMAT parquet, COMPRESSION zstd)""")
