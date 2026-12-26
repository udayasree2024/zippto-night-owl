# Run after 01, 02, 03 (same database)
import duckdb
c=duckdb.connect('zippto.db'); q=lambda s:c.execute(s).fetchall(); one=lambda s:q(s)[0][0]
def md(head,rows): return '\n'.join(['| '+' | '.join(head)+' |','|'+'---|'*len(head)]+['| '+' | '.join(f'{v:,.2f}' if isinstance(v,float) else f'{v:,}' if isinstance(v,int) else str(v) for v in r)+' |' for r in rows])
raw=one('select count(*) from raw'); ex=raw-one('select count(*) from (select distinct * from raw)'); ded=one('select count(*) from dedup')
test=one('select count(*) from dedup where is_test'); ref=one('select count(*) from refunds_clean'); can=one("select count(*) from dedup where status='CANCELLED' and not is_test"); fin=one('select count(*) from orders_clean')
assert ded-test-ref-can==fin
city=one("select count(*) from raw where city not in ('Bengaluru','Mumbai','Gurugram','Hyderabad')"); utc=one("select count(*) from raw where created_at like '%Z'")
steps=[('Raw file','-',raw,0,raw),('Exact duplicate rows','removed',raw,ex,raw-ex),('Same order logged by both systems','removed after IST and city fix',raw-ex,raw-ex-ded,ded),
 ('Test orders','removed (is_test)',ded,test,ded-test),('Refund rows (negative)','moved to refund table, linked by order_id',ded-test,ref,ded-test-ref),('Cancelled orders','excluded',ded-test-ref,can,fin)]
m1='# M1 Data quality\n\n'+md(['Issue','Fix','Rows before','Rows affected','Rows after'],steps)+f'\n\nStandardised in place (no rows removed):\n\n'+md(['Issue','Fix','Raw rows affected'],[('City spelling variants','mapped to 4 city names',city),('UTC timestamps (legacy_pos)','+5:30 to IST',utc)])+f'\n\nWhy time zone matters: {one("""select count(*) from raw where created_at like \'%Z\' and (substr(created_at,12,2)::int<4) <> (hour(strptime(created_at,\'%Y-%m-%dT%H:%M:%SZ\')+interval 330 minute)<4)"""):,} raw UTC rows would fall in the wrong night/day group if left unconverted.\n'
base="""with x as (select *, case when hour(created_ist)<4 then '1 Night 00-04' when hour(created_ist)<12 then '2 Morning 04-12' when hour(created_ist)<17 then '3 Afternoon 12-17' else '4 Evening 17-24' end band,
 count(*) over(partition by store_id, created_ist::date, hour(created_ist)<4) k from margin)
select {g}, count(*), avg(gmv), avg(0.22*(gmv-discount)+delivery_fee), avg(rider_cost_per_order), 7.0, avg(case when hour(created_ist)<4 then 2300.0/k else 0 end) sc
from (select x.*, r.rider_cost_per_order from x join rider r on hour(x.created_ist)=r.hour) group by all order by {g}"""
def econ(g): 
    n=g.count(',')+1
    return [tuple(r[:n])+(r[n],)+tuple(float(v) for v in r[n+1:])+(float(r[n+2])-float(r[n+3])-7-float(r[n+5]),) for r in q(base.format(g=g))]
H=['Orders','GMV','Net revenue','Rider','Packaging','Store','Margin']
m2='# M2 Unit economics since launch (INR per order; refunds not deducted)\n\n'+md(['Hour band']+H,econ('band'))+'\n\n'+md(['City','Hour band']+H,econ('city, band'))
# Scenario: night orders if everyone paid the fee (control behaviour)
sc=q("""with a as (select * from read_csv('experiment_assignment.csv')),
 n as (select city, experiment_group g, count(*) n, avg(order_margin) m from margin join a using(customer_id) where period='night' group by all),
 s as (select experiment_group g, count(*) u from a group by 1)
 select city, n.n*(select sum(u) from s)/s.u::double orders, m, night_cost from n join s using(g) join store_cost using(city) where g='control' order by city""")
rows=[(a,float(o),float(m),float(k/o),float(m-k/o),float(o*m-k)) for a,o,m,k in [(x,float(y),float(z),float(w)) for x,y,z,w in sc]]
m2+='\n\n## Estimate: night with no free delivery\n\nAssumes all users behave like the control group.\n\n'+md(['City','Night orders (8 wk)','Margin before store','Store cost per order','Margin per order','Total INR'],rows)+'\n'
open('M1_data_quality.md','w').write(m1); open('M2_unit_economics.md','w').write(m2)
print(m1); print(m2)
