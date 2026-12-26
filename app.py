import sqlite3
import threading

import pandas as pd
import streamlit as st

import queries as q

st.set_page_config(page_title="Online Retail Sales Insights", layout="wide")


@st.cache_resource(show_spinner="Cleaning data...")
def load_db():
    df = pd.read_csv("online_retail.csv.gz", dtype={"InvoiceNo": str, "StockCode": str})
    raw_rows = len(df)
    df = df.drop_duplicates()
    # keep real products only (no postage/fees) with a positive price
    df = df[df.StockCode.str.match(r"\d{5}") & (df.UnitPrice > 0)].copy()
    df.columns = df.columns.str.lower()
    df["month"] = pd.to_datetime(df.invoicedate, format="mixed", dayfirst=True).dt.strftime("%Y-%m")
    df["cancelled"] = df.invoiceno.str.startswith("C").astype(int)
    df["amount"] = df.quantity * df.unitprice  # negative for cancellations
    con = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql("sales", con, index=False)
    return con, threading.Lock(), raw_rows, raw_rows - len(df)


con, lock, raw_rows, removed = load_db()


@st.cache_data
def run(sql, country="All"):
    with lock:
        return pd.read_sql(sql, con, params={"country": country})


st.title("Online Retail Sales Insights")
st.caption("Real transactions of a UK online retailer, 1 Dec 2010 to 9 Dec 2011. "
           f"{raw_rows:,} raw rows, {removed:,} removed (duplicates, fees, zero price).")

names = run("SELECT DISTINCT country FROM sales ORDER BY country").country.tolist()
country = st.sidebar.selectbox("Country", ["All"] + names)

k = run(q.KPIS, country).iloc[0]
cols = st.columns(4)
cols[0].metric("Net revenue", f"£{k.revenue:,.0f}")
cols[1].metric("Orders", f"{int(k.orders):,}")
cols[2].metric("Known customers", f"{int(k.customers):,}")
cols[3].metric("Value cancelled", f"{k.cancelled_pct or 0:.1f}%")

monthly = run(q.MONTHLY, country)
groups = run(q.CUSTOMER_GROUPS, country)
repeat = run(q.REPEAT, country).iloc[0]

st.subheader("Key findings")
if len(groups) == 5:
    st.markdown(f"- The top 20% of customers bring **{groups.share_pct[0]:.1f}%** of identified-customer revenue.")
    st.markdown(f"- **{repeat.customers_pct:.1f}%** of customers ordered more than once and "
                f"bring **{repeat.revenue_pct:.1f}%** of that revenue.")
full = monthly[monthly.month != "2011-12"]  # December 2011 is incomplete
if len(full):
    best = full.loc[full.revenue.idxmax()]
    st.markdown(f"- Best full month was **{best.month}** at **£{best.revenue:,.0f}**, "
                f"**{best.revenue / full.revenue.mean():.1f}x** the monthly average.")

st.subheader("Monthly net revenue")
st.bar_chart(monthly, x="month", y="revenue")
st.caption("December 2011 covers only 9 days.")
st.dataframe(monthly, hide_index=True)

left, right = st.columns(2)
left.subheader("Top 10 products")
left.dataframe(run(q.TOP_PRODUCTS, country), hide_index=True)
right.subheader("Customer groups (1 = top 20%)")
right.dataframe(groups, hide_index=True)
right.subheader("Top 5 countries")
right.dataframe(run(q.COUNTRIES), hide_index=True)

st.download_button("Download monthly summary (CSV)", monthly.to_csv(index=False), "monthly_summary.csv")
with st.expander("SQL used for monthly growth"):
    st.code(q.MONTHLY, language="sql")
