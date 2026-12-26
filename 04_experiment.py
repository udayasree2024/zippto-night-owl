# Run after 01_clean.sql (same database). Needs duckdb, numpy, scipy, pandas.
import duckdb, numpy as np
from scipy import stats
c=duckdb.connect('zippto.db')
u=c.sql("""
with o as (select customer_id, created_ist t, hour(created_ist)<4 night, gmv,
   0.22*(gmv-discount)+delivery_fee-r.rider_cost_per_order-7 m
 from orders_clean join read_csv('cost_rider_by_hour.csv') r on hour(created_ist)=r.hour),
a as (select customer_id,
 count(*) filter(where t<'2026-09-28') pre_orders,
 coalesce(sum(gmv) filter(where t<'2026-09-28'),0) pre_gmv,
 count(*) filter(where t>='2026-09-28' and night) n_orders,
 coalesce(sum(gmv) filter(where t>='2026-09-28' and night),0) n_gmv,
 coalesce(sum(m) filter(where t>='2026-09-28' and night),0) n_margin,
 count(*) filter(where t>='2026-09-28' and not night) d_orders,
 coalesce(sum(m) filter(where t>='2026-09-28'),0) all_margin
 from o group by 1)
select e.customer_id, e.experiment_group g, cu.city, date_diff('day',cu.signup_date::date,date '2026-09-28') tenure,
 coalesce(a.* exclude(customer_id),0)
from read_csv('experiment_assignment.csv') e join read_csv('customers.csv') cu using(customer_id) left join a using(customer_id)
""" if False else """
with o as (select customer_id, created_ist t, hour(created_ist)<4 night, gmv,
   0.22*(gmv-discount)+delivery_fee-r.rider_cost_per_order-7 m
 from orders_clean join read_csv('cost_rider_by_hour.csv') r on hour(created_ist)=r.hour),
a as (select customer_id,
 count(*) filter(where t<'2026-09-28') pre_orders,
 sum(gmv) filter(where t<'2026-09-28') pre_gmv,
 count(*) filter(where t>='2026-09-28' and night) n_orders,
 sum(gmv) filter(where t>='2026-09-28' and night) n_gmv,
 sum(m) filter(where t>='2026-09-28' and night) n_margin,
 count(*) filter(where t>='2026-09-28' and not night) d_orders,
 sum(m) filter(where t>='2026-09-28') all_margin
 from o group by 1)
select e.customer_id, e.experiment_group g, cu.city, date_diff('day',cu.signup_date::date,date '2026-09-28') tenure,
 pre_orders,pre_gmv,n_orders,n_gmv,n_margin,d_orders,all_margin
from read_csv('experiment_assignment.csv') e join read_csv('customers.csv') cu using(customer_id) left join a using(customer_id)
""").df()
cols=['pre_orders','pre_gmv','n_orders','n_gmv','n_margin','d_orders','all_margin']
u[cols]=u[cols].fillna(0)
T,C=u[u.g=='free_delivery'],u[u.g=='control']
print('SIZE',len(T),len(C),'SRM p',stats.binomtest(len(T),len(u)).pvalue)
ct=u.groupby(['city','g']).size().unstack(); print('city balance p',stats.chi2_contingency(ct)[1])
for k in ['tenure','pre_orders','pre_gmv']: print('balance',k,T[k].mean(),C[k].mean(),'p',stats.ttest_ind(T[k],C[k],equal_var=False).pvalue)
def show(name,x,y,vx=None,vy=None):
    a,b=x.mean(),y.mean(); va,vb=x.var()/len(x),y.var()/len(y); d=a-b; se=(va+vb)**.5
    lse=(va/b**2+a*a*vb/b**4)**.5
    print(f'{name}: T={a:.4f} C={b:.4f} diff={d:.4f} CI[{d-1.96*se:.4f},{d+1.96*se:.4f}] lift={100*d/b:.2f}% CI[{100*(d/b-1.96*lse):.2f},{100*(d/b+1.96*lse):.2f}] p={stats.ttest_ind(x,y,equal_var=False).pvalue:.2g}')
show('conversion',(T.n_orders>0)*1.0,(C.n_orders>0)*1.0)
for k in ['n_orders','n_margin','d_orders','all_margin']: show(k,T[k],C[k])
# AOV is a ratio: delta method
def ratio(d,num,den):
    r=d[num].sum()/d[den].sum(); z=d[num]-r*d[den]; return r,z.var()/len(d)/d[den].mean()**2
for name,num in [('night AOV','n_gmv'),('night margin per order','n_margin')]:
    (a,va),(b,vb)=ratio(T,num,'n_orders'),ratio(C,num,'n_orders'); d=a-b; se=(va+vb)**.5
    print(f'{name}: T={a:.2f} C={b:.2f} diff={d:.2f} CI[{d-1.96*se:.2f},{d+1.96*se:.2f}] p={2*stats.norm.sf(abs(d/se)):.2g}')
print('TOTAL night orders',T.n_orders.sum(),C.n_orders.sum())
# Novelty: weekly lift in night orders per assigned user
w=c.sql("""select date_diff('day',date '2026-09-28',created_ist::date)//7+1 wk, experiment_group g, count(*) n
 from orders_clean join read_csv('experiment_assignment.csv') using(customer_id)
 where hour(created_ist)<4 and created_ist>='2026-09-28' group by all""").df().pivot(index='wk',columns='g',values='n')
w['lift_pct']=100*((w.free_delivery/len(T))/(w.control/len(C))-1); print(w)
