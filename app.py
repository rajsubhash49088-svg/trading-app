import time
import ccxt
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

# App Page Setup
st.set_page_config(page_title="BTC & Gold Signal", layout="wide")
st.title("📊 BTC/USD & Gold (XAU/USD) - 15m Trend")

# Indicator Calculation using Pandas
def add_indicators(df):
    df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['EMA_50'] = df['Close'].ewm(span=50, adjust=False).mean()
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

def get_signal(df):
    last = df.iloc[-1]
    if last['EMA_20'] > last['EMA_50'] and last['RSI'] > 50:
        return "🟢 BUY (Uptrend)"
    elif last['EMA_20'] < last['EMA_50'] and last['RSI'] < 50:
        return "🔴 SELL (Downtrend)"
    else:
        return "🟡 WAIT (Sideways)"

col1, col2 = st.columns(2)

# 1. BTC/USD Data (Kraken)
with col1:
    st.subheader("🪙 BTC/USD (15m)")
    try:
        exchange = ccxt.kraken()
        bars = exchange.fetch_ohlcv('BTC/USD', timeframe='15m', limit=100)
        df_btc = pd.DataFrame(bars, columns=['Time', 'Open', 'High', 'Low', 'Close', 'Volume'])
        df_btc = add_indicators(df_btc)
        btc_price = df_btc['Close'].iloc[-1]
        btc_sig = get_signal(df_btc)
        st.metric("BTC Price", f"${btc_price:,.2f}")
        st.success(f"Signal: {btc_sig}")
    except Exception as e:
        st.error(f"BTC Error: {e}")

# 2. Gold (XAU/USD) Data (Yahoo Finance)
with col2:
    st.subheader("🥇 GOLD / XAUUSD (15m)")
    try:
        df_gold = yf.download("GC=F", period="5d", interval="15m", progress=False)
        if isinstance(df_gold.columns, pd.MultiIndex):
            df_gold.columns = df_gold.columns.get_level_values(0)
        df_gold = add_indicators(df_gold)
        gold_price = float(df_gold['Close'].iloc[-1])
        gold_sig = get_signal(df_gold)
        st.metric("Gold Price", f"${gold_price:,.2f}")
        st.success(f"Signal: {gold_sig}")
    except Exception as e:
        st.error(f"Gold Error: {e}")

if st.button("🔄 Refresh Data"):
    st.rerun()
