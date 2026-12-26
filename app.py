import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet("data.parquet")

df = load()
BANDS = {"All": (0, 24), "Night 00-04": (0, 4), "Morning 04-12": (4, 12),
         "Afternoon 12-17": (12, 17), "Evening 17-24": (17, 24)}
st.title("Zippto Night Owl")
a, b, c, d = st.columns(4)
city = a.selectbox("City", ["All"] + sorted(df.city.unique()))
band = b.selectbox("Hour band", list(BANDS))
week = c.selectbox("Week", ["All", "Since launch (W9-16)"] + [f"W{i}" for i in range(1, 17)])
grp = d.selectbox("Experiment group", ["All", "Control", "Free delivery"])

lo, hi = BANDS[band]
x = df[(df.hour >= lo) & (df.hour < hi)]
if city != "All":
    x = x[x.city == city]
if grp != "All":
    x = x[x.grp == grp]
trend = x
if week.startswith("Since"):
    x = x[x.week >= 9]
elif week != "All":
    x = x[x.week == int(week[1:])]

# Drill-down: city -> store -> hour
e, f = st.columns(2)
dcity = e.selectbox("Drill into city", ["All"] + sorted(x.city.unique()))
store = "All"
if dcity != "All":
    x, trend = x[x.city == dcity], trend[trend.city == dcity]
    store = f.selectbox("Drill into store", ["All"] + sorted(x.store_id.unique()))
    if store != "All":
        x, trend = x[x.store_id == store], trend[trend.store_id == store]

def metrics(g):
    per_customer = g.customer_id.value_counts()
    return {"Orders": len(g), "GMV": g.gmv.sum(), "AOV": g.gmv.mean(), "Margin/order": g.margin.mean(),
            "Repeat rate %": 100 * (per_customer >= 2).mean(), "On-time %": 100 * g.on_time.mean()}

if x.empty:
    st.info("No orders for this selection.")
else:
    m = metrics(x)
    fmt = ["{:,.0f}", "INR {:,.0f}", "INR {:,.2f}", "INR {:,.2f}", "{:.2f}%", "{:.2f}%"]
    for col, (name, value), f_ in zip(st.columns(6), m.items(), fmt):
        col.metric(name.replace(" %", ""), f"INR {value/1e7:.2f} Cr" if name == "GMV" and value >= 1e7 else f_.format(value))
    st.subheader("Weekly trend (night launched in W9)")
    measure = st.selectbox("Measure", list(m))
    st.bar_chart(pd.Series({w: metrics(g)[measure] for w, g in trend.groupby("week")}, name=measure))
    level = "city" if dcity == "All" else "store_id" if store == "All" else "hour"
    st.subheader(f"Breakdown by {level.replace('_id', '')}")
    st.dataframe(pd.DataFrame({k: metrics(g) for k, g in x.groupby(level)}).T.round(2), width="stretch")

st.caption("Delivered orders, IST, test and duplicate rows removed. Margin = 22% x (GMV - discount) + delivery fee "
           "- rider - INR 7 packaging - allocated night store cost. Refunds not deducted.")
