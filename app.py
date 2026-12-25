import sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Sales Insights Dashboard", layout="wide")
COLS = ["order_date", "region", "product", "units", "unit_price", "cost"]

@st.cache_data
def sample_data(n=1500):
    """Synthetic demo data (not real business data)."""
    r = np.random.default_rng(42)
    price = {"Laptop": 55000, "Monitor": 12000, "Keyboard": 1500, "Headset": 2500}
    product = r.choice(list(price), n)
    unit_price = np.array([price[p] for p in product])
    units = r.integers(1, 8, n)
    return pd.DataFrame({
        "order_date": pd.Timestamp("2025-01-01") + pd.to_timedelta(r.integers(0, 365, n), "D"),
        "region": r.choice(["North", "South", "East", "West"], n),
        "product": product, "units": units, "unit_price": unit_price,
        "cost": (units * unit_price * r.uniform(0.65, 0.95, n)).round(2)})

def query(df, sql):
    with sqlite3.connect(":memory:") as con:
        df.to_sql("sales", con, index=False)
        return pd.read_sql(sql, con)

st.title("Sales Insights Dashboard")
file = st.sidebar.file_uploader("Upload CSV", type="csv")
st.sidebar.caption("Columns: " + ", ".join(COLS) + ". Without a file, synthetic demo data is shown.")

if file:
    df = pd.read_csv(file)
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        st.error("Missing columns: " + ", ".join(missing))
        st.stop()
else:
    df = sample_data()

# Cleaning: fix types, drop bad and duplicate rows
rows = len(df)
df = df[COLS].copy()
df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
for c in ["units", "unit_price", "cost"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna()
if file:
    df = df.drop_duplicates()
st.sidebar.write(f"Rows removed in cleaning: {rows - len(df)}")

regions = st.sidebar.multiselect("Region", sorted(df.region.unique()), sorted(df.region.unique()))
df = df[df.region.isin(regions)]
if df.empty:
    st.warning("No data for this selection.")
    st.stop()

df["revenue"] = df.units * df.unit_price
df["profit"] = df.revenue - df.cost
df["month"] = df.order_date.dt.strftime("%Y-%m")

revenue, profit = df.revenue.sum(), df.profit.sum()
a, b, c = st.columns(3)
a.metric("Revenue", f"₹{revenue:,.0f}")
b.metric("Profit", f"₹{profit:,.0f}")
c.metric("Margin", f"{profit / revenue:.1%}" if revenue else "n/a")

st.subheader("Monthly revenue")
st.line_chart(query(df, "SELECT month, SUM(revenue) AS revenue FROM sales GROUP BY month ORDER BY month"), x="month", y="revenue")

by_product = query(df, "SELECT product, SUM(revenue) AS revenue, SUM(profit) AS profit FROM sales GROUP BY product ORDER BY profit DESC")
by_region = query(df, "SELECT region, SUM(revenue) AS revenue, SUM(profit) AS profit FROM sales GROUP BY region ORDER BY profit DESC")
left, right = st.columns(2)
left.subheader("By product")
left.dataframe(by_product, hide_index=True)
right.subheader("By region")
right.dataframe(by_region, hide_index=True)

st.subheader("Key insights")
st.write(f"- Most profitable product: **{by_product.iloc[0]['product']}**")
st.write(f"- Most profitable region: **{by_region.iloc[0]['region']}**")
st.write(f"- Least profitable region: **{by_region.iloc[-1]['region']}**")
st.download_button("Download summary (CSV)", by_region.to_csv(index=False), "region_summary.csv")
