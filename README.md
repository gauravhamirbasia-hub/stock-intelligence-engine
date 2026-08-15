# Stock Intelligence Engine — Version 2

A transparent 100-point NSE stock research dashboard.

## What it includes
- 100-point scorecard
- Business Quality
- Balance Sheet
- Earnings Quality
- Valuation
- Growth Visibility
- Management & Governance
- Market Behaviour
- Analyst/Fund-house recommendation upload
- Automatic risk flags
- Price chart
- Data provenance/confidence panel

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Analyst CSV
Optional columns:
- Analyst
- Recommendation
- TargetPrice
- Date

Recommendation values can include Buy, Strong Buy, Accumulate, Hold, Neutral, Sell, Reduce.

## Deployment
Push the project to GitHub and deploy `app.py` through Streamlit Community Cloud.

## Important
This version uses yfinance for the free market-data layer. It is NOT yet an NSE-primary-data system. Before investment decisions, verify material numbers against primary company/exchange filings.

The next production layer should add:
1. NSE/company filing ingestion
2. 3Y/5Y financial statements
3. cash-flow quality
4. peer comparison
5. historical valuation bands
6. promoter pledge/holding changes
7. institutional ownership changes
8. analyst recommendation history and accuracy
9. source/date lineage for every metric
10. historical score snapshots
