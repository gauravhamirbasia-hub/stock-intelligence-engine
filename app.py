
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import yfinance as yf

st.set_page_config(page_title="Stock Intelligence Engine", page_icon="📈", layout="wide")

# ---------------- THEME ----------------
st.markdown("""
<style>
.block-container {padding-top: 1.2rem; max-width: 1400px;}
.score-card {padding:18px;border:1px solid #ddd;border-radius:14px;background:#fafafa;}
.big-score {font-size:42px;font-weight:700;}
.verdict {font-size:26px;font-weight:700;}
.small {font-size:12px;color:#666;}
</style>
""", unsafe_allow_html=True)

WEIGHTS = {
    "Business Quality":20, "Balance Sheet":15, "Earnings Quality":15,
    "Valuation":20, "Growth Visibility":10, "Management & Governance":10,
    "Market Behaviour":5, "Analyst Consensus":5
}

def pct(x):
    return np.nan if x is None else x*100

def fmt(x, suffix=""):
    if x is None or (isinstance(x,float) and np.isnan(x)): return "N/A"
    return f"{x:.2f}{suffix}"

@st.cache_data(ttl=3600)
def get_market_data(ticker):
    t=yf.Ticker(ticker)
    info=t.info
    hist=t.history(period="2y", auto_adjust=False)
    return info,hist

def val(info,key):
    x=info.get(key)
    return x if isinstance(x,(int,float)) else np.nan

def score_metric(value, thresholds, max_points):
    if pd.isna(value): return 0
    pts=0
    for threshold,points in thresholds:
        if value >= threshold: pts=points
    return min(pts,max_points)

def verdict(score):
    if score>=85:return "🟢 STRONG BUY"
    if score>=75:return "🟢 BUY"
    if score>=65:return "🟢 ACCUMULATE"
    if score>=55:return "🟡 WATCH"
    if score>=45:return "🟠 AVOID AT CURRENT VALUATION"
    return "🔴 AVOID"

def analyse(info,hist,analyst_df=None):
    price=float(hist["Close"].iloc[-1])
    ret1=price/float(hist["Close"].iloc[0])-1 if len(hist)>1 else np.nan

    pe=val(info,"trailingPE"); pb=val(info,"priceToBook"); ev=val(info,"enterpriseToEbitda")
    roe=val(info,"returnOnEquity"); roa=val(info,"returnOnAssets")
    de=val(info,"debtToEquity"); rg=val(info,"revenueGrowth"); eg=val(info,"earningsGrowth")
    pm=val(info,"profitMargins"); om=val(info,"operatingMargins")
    promoter=val(info,"heldPercentInsiders")

    business=0
    business += 7 if not pd.isna(roe) and roe>=.18 else 5 if not pd.isna(roe) and roe>=.12 else 3 if not pd.isna(roe) and roe>=.08 else 0
    business += 5 if not pd.isna(roa) and roa>=.08 else 3 if not pd.isna(roa) and roa>=.04 else 1 if not pd.isna(roa) else 0
    business += 5 if not pd.isna(rg) and rg>=.15 else 3 if not pd.isna(rg) and rg>=.08 else 1 if not pd.isna(rg) and rg>=0 else 0
    business += 3 if not pd.isna(pm) and pm>=.15 else 2 if not pd.isna(pm) and pm>=.08 else 1 if not pd.isna(pm) else 0
    business=min(business,20)

    balance=15
    if not pd.isna(de):
        balance-=5 if de>150 else 3 if de>100 else 1 if de>50 else 0
    else: balance=8
    balance=max(0,balance)

    earnings=0
    earnings += 8 if not pd.isna(eg) and eg>=.15 else 6 if not pd.isna(eg) and eg>=.08 else 3 if not pd.isna(eg) and eg>=0 else 0
    earnings += 4 if not pd.isna(pm) and pm>=.15 else 2 if not pd.isna(pm) and pm>=.08 else 1 if not pd.isna(pm) else 0
    earnings += 3 if not pd.isna(om) and om>=.15 else 2 if not pd.isna(om) and om>=.08 else 1 if not pd.isna(om) else 0
    earnings=min(earnings,15)

    valuation=10
    valuation += 5 if not pd.isna(pe) and pe<=20 else 3 if not pd.isna(pe) and pe<=30 else 1 if not pd.isna(pe) and pe<=45 else 0
    valuation += 3 if not pd.isna(pb) and pb<=3 else 2 if not pd.isna(pb) and pb<=5 else 0
    valuation += 2 if not pd.isna(ev) and ev<=15 else 1 if not pd.isna(ev) and ev<=25 else 0
    valuation=min(valuation,20)

    growth=0
    growth += 5 if not pd.isna(rg) and rg>=.15 else 3 if not pd.isna(rg) and rg>=.08 else 1 if not pd.isna(rg) and rg>=0 else 0
    growth += 5 if not pd.isna(eg) and eg>=.15 else 3 if not pd.isna(eg) and eg>=.08 else 1 if not pd.isna(eg) and eg>=0 else 0

    mgmt=5
    mgmt += 3 if not pd.isna(promoter) and promoter>=.40 else 2 if not pd.isna(promoter) and promoter>=.20 else 1 if not pd.isna(promoter) else 0
    mgmt += 1 if val(info,"dividendYield")>0 else 0
    mgmt=min(mgmt,10)

    market=5 if ret1>=.20 else 4 if ret1>=0 else 2 if ret1>=-.20 else 1

    analyst=0
    analyst_summary="No analyst data entered."
    if analyst_df is not None and not analyst_df.empty:
        rec=analyst_df["Recommendation"].astype(str).str.lower()
        buy=rec.isin(["buy","strong buy","accumulate"]).sum()
        hold=rec.isin(["hold","neutral"]).sum()
        sell=rec.isin(["sell","reduce"]).sum()
        total=len(rec)
        analyst=round(5*((buy + 0.5*hold)/max(total,1)),2)
        analyst_summary=f"{buy} positive / {hold} neutral / {sell} negative recommendations."
    scores=[business,balance,earnings,valuation,growth,mgmt,market,analyst]
    total=round(sum(scores),2)

    flags=[]
    if not pd.isna(de) and de>150: flags.append("High debt-to-equity.")
    if not pd.isna(eg) and eg<0: flags.append("Negative earnings growth.")
    if not pd.isna(rg) and rg<0: flags.append("Negative revenue growth.")
    if not pd.isna(roe) and roe<.08: flags.append("Low ROE.")
    if not pd.isna(pe) and pe>45: flags.append("High trailing P/E.")
    if not pd.isna(ret1) and ret1<-.30: flags.append("1-year price decline exceeds 30%.")
    if pd.isna(roe) or pd.isna(eg) or pd.isna(de): flags.append("Some key metrics unavailable; confidence should be reduced.")

    metrics={
        "Price":price,"P/E":pe,"P/B":pb,"EV/EBITDA":ev,"ROE":roe,"ROA":roa,
        "Debt/Equity":de,"Revenue Growth":rg,"Earnings Growth":eg,
        "Profit Margin":pm,"Operating Margin":om,"Promoter/Insider":promoter,
        "1Y Return":ret1
    }
    score_df=pd.DataFrame({"Parameter":list(WEIGHTS),"Score":scores,"Max":list(WEIGHTS.values())})
    score_df["Percent"]=round(score_df.Score/score_df.Max*100,0)
    return total,verdict(total),score_df,metrics,flags,analyst_summary

# ---------------- SIDEBAR ----------------
st.sidebar.title("📈 Stock Intelligence Engine")
ticker=st.sidebar.text_input("NSE ticker","TCS.NS").upper().strip()
st.sidebar.caption("Examples: TCS.NS · INFY.NS · HDFCBANK.NS · JANA.NS")
uploaded=st.sidebar.file_uploader("Optional analyst recommendations CSV",type=["csv"])

analyst_df=None
if uploaded:
    try:
        analyst_df=pd.read_csv(uploaded)
        required={"Recommendation"}
        if not required.issubset(analyst_df.columns):
            st.sidebar.error("CSV must contain a Recommendation column.")
            analyst_df=None
    except Exception as e:
        st.sidebar.error(str(e))

if st.sidebar.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

# ---------------- DATA ----------------
try:
    info,hist=get_market_data(ticker)
    if hist.empty: raise ValueError("No price data returned.")
except Exception as e:
    st.error(f"Unable to load {ticker}. Verify the NSE ticker and internet/data availability.")
    st.info("Example: TCS.NS")
    st.stop()

total,v,score_df,metrics,flags,analyst_summary=analyse(info,hist,analyst_df)
company=info.get("longName") or info.get("shortName") or ticker

st.title(company)
st.caption(f"{ticker} · Last market data returned: {hist.index[-1].date()}")

a,b,c=st.columns(3)
a.metric("Overall Score",f"{total}/100")
b.metric("Latest Price",f"₹{metrics['Price']:,.2f}")
c.markdown(f"<div class='verdict'>{v}</div>",unsafe_allow_html=True)

tabs=st.tabs(["🎯 Decision","📊 Fundamentals","💰 Valuation","🚨 Risks","📈 Market","🧾 Analyst View","🔎 Data Quality"])

with tabs[0]:
    st.subheader("Decision Scorecard")
    st.dataframe(score_df,use_container_width=True,hide_index=True)
    st.subheader("Decision logic")
    if total>=75: st.success("The current rules classify this stock as BUY/ACCUMULATE. This is a screening output, not a guarantee of future returns.")
    elif total>=55: st.warning("The stock needs deeper research before an investment decision.")
    else: st.error("The current rules identify too many weaknesses or valuation concerns.")
    st.write("**Analyst input:**",analyst_summary)

with tabs[1]:
    st.subheader("Core financial indicators")
    rows=[]
    for k,x in metrics.items():
        display=x
        if k in ["ROE","ROA","Revenue Growth","Earnings Growth","Profit Margin","Operating Margin","Promoter/Insider","1Y Return"] and not pd.isna(x):
            display=f"{x*100:.1f}%"
        elif not pd.isna(x): display=f"{x:.2f}"
        else: display="N/A"
        rows.append([k,display])
    st.dataframe(pd.DataFrame(rows,columns=["Metric","Value"]),use_container_width=True,hide_index=True)

with tabs[2]:
    st.subheader("Valuation")
    st.write("Current valuation is assessed using P/E, P/B and EV/EBITDA heuristics.")
    st.metric("Valuation Score",f"{int(score_df.loc[score_df.Parameter=='Valuation','Score'].iloc[0])}/20")
    st.info("For a production-grade version, historical 3Y/5Y valuation bands and sector-peer medians should be added before treating valuation as investment-grade.")

with tabs[3]:
    st.subheader("🚨 Automated Risk Flags")
    if flags:
        for f in flags: st.warning(f)
    else: st.success("No automated red flag triggered.")
    st.caption("Flags are screening alerts. They do not replace reading annual reports, exchange disclosures and audit notes.")

with tabs[4]:
    st.subheader("2-Year Price Trend")
    st.line_chart(hist["Close"])
    st.write(f"1-year return: {metrics['1Y Return']*100:.1f}%" if not pd.isna(metrics["1Y Return"]) else "1-year return unavailable.")

with tabs[5]:
    st.subheader("Analyst / Fund-house recommendations")
    if analyst_df is None or analyst_df.empty:
        st.info("Upload a CSV with at least: Analyst, Recommendation, TargetPrice, Date. This module deliberately does not invent analyst recommendations.")
    else:
        st.dataframe(analyst_df,use_container_width=True,hide_index=True)
        if "TargetPrice" in analyst_df.columns:
            tp=pd.to_numeric(analyst_df["TargetPrice"],errors="coerce").dropna()
            if len(tp):
                st.metric("Average target",f"₹{tp.mean():,.2f}",f"{(tp.mean()/metrics['Price']-1)*100:.1f}% upside")

with tabs[6]:
    st.subheader("Data provenance & confidence")
    st.write("Market data provider used by this free prototype: yfinance. The application labels this clearly so you can distinguish market-data retrieval from verified primary filings.")
    st.write("**Before acting on a result:** verify important figures against NSE/company filings and the latest annual/quarterly report.")
    st.write("A production version should store source URL, filing date, period, raw value and calculation for every metric.")
    st.warning("This application is a research/screening tool, not personalized investment advice.")

st.divider()
st.caption("Version 2 · Transparent 100-point framework · Research only")
