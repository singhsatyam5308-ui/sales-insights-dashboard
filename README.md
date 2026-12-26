# Online Retail Sales Insights

Streamlit dashboard on 541,909 real transaction rows from a UK online retailer (Dec 2010 to Dec 2011).
Pandas cleans the data; SQLite answers the questions using CTEs and window functions.

## Findings (all countries)
- The top 20% of customers bring 73.7% of identified-customer revenue.
- 65.3% of customers ordered more than once and bring 93.5% of that revenue.
- November 2011 was the best month: £1,427,121, 1.8x the average full month.

## SQL used (`queries.py`)
| Question | Technique |
|---|---|
| Monthly growth and running total | CTE, `LAG`, `SUM() OVER` |
| Top products and their share | CTE, `RANK`, `SUM() OVER` |
| Customer spend groups | chained CTEs, `NTILE(5)` |
| Repeat customers | CTE, conditional aggregation |

## Cleaning and limits
- Removed exact duplicates, non-product lines (postage, fees) and zero or negative prices.
- Cancellations are kept as negative amounts, so revenue is net.
- Rows without a customer ID count in revenue but not in customer analysis.
- The data has no cost column, so profit is not reported. December 2011 has only 9 days.

## Run
`pip install -r requirements.txt` then `streamlit run app.py`

## Data
Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5BW33 (CC BY 4.0). Copy taken from the Databricks
*Spark: The Definitive Guide* repository.
