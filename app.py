import time
import ccxt
# exchange = ccxt.binance()
exchange = ccxt.kraken()

import pandas as pd
import pandas_ta as ta
import requests
import streamlit as st
import yfinance as yf

# App Page Setup
st.set_page_config(page_title="BTC & Gold 15m Signal Scanner", layout="wide")
st.title("📊 BTC/USD & Gold (XAU/USD) — 15m Live Signal App")

# Telegram Alert Function (Optional)
TELEGRAM_TOKEN = "APNA_BOT_TOKEN_YAHAN_DALEIN"
CHAT_ID = "APNA_CHAT_ID_YAHAN_DALEIN"

def send_telegram(msg):
    if TELEGRAM_TOKEN != "APNA_BOT_TOKEN_YAHAN_DALEIN":
        url = f"https://telegram.org{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": CHAT_ID, "text": msg})

# Data Fetch Function
def get_data(asset):
    if asset == "BTC/USD":
        exchange = ccxt.binance()
        bars = exchange.fetch_ohlcv("BTC/USDT", timeframe="15m", limit=100)
        df = pd.DataFrame(
            bars, columns=["time", "open", "high", "low", "close", "volume"]
        )
    else:  # Gold Futures (XAU/USD proxy)
        df = yf.download("GC=F", period="5d", interval="15m", progress=False)
        df = df.reset_index()
        df.columns = [
            col[0].lower() if isinstance(col, tuple) else col.lower()
            for col in df.columns
        ]

    # Indicators Calculate Karein
    df["EMA_50"] = ta.ema(df["close"], length=50)
    df["RSI"] = ta.rsi(df["close"], length=14)
    macd = ta.macd(df["close"])
    df["MACD"] = macd["MACD_12_26_9"]
    df["MACD_Signal"] = macd["MACDs_12_26_9"]
    df["ATR"] = ta.atr(df["high"], df["low"], df["close"], length=14)
    return df

# Signal Check Function
def check_signal(df, asset_name):
    last = df.iloc[-1]
    prev = df.iloc[-2]
    price = round(last["close"], 2)
    atr = round(last["ATR"], 2)

    signal = "WAIT (No Clear Trend)"
    sl, tp = 0, 0

    # Bullish Condition
    if (
        last["close"] > last["EMA_50"]
        and prev["MACD"] < prev["MACD_Signal"]
        and last["MACD"] > last["MACD_Signal"]
        and last["RSI"] < 65
    ):
        signal = "🟢 BUY SIGNAL"
        sl = round(price - (1.5 * atr), 2)
        tp = round(price + (2.5 * atr), 2)
        send_telegram(
            f"{signal} on {asset_name} (15m)\nEntry: {price}\nSL: {sl} | TP: {tp}"
        )

    # Bearish Condition
    elif (
        last["close"] < last["EMA_50"]
        and prev["MACD"] > prev["MACD_Signal"]
        and last["MACD"] < last["MACD_Signal"]
        and last["RSI"] > 35
    ):
        signal = "🔴 SELL SIGNAL"
        sl = round(price + (1.5 * atr), 2)
        tp = round(price - (2.5 * atr), 2)
        send_telegram(
            f"{signal} on {asset_name} (15m)\nEntry: {price}\nSL: {sl} | TP: {tp}"
        )

    return price, round(last["RSI"], 1), signal, sl, tp

# Dashboard Display
col1, col2 = st.columns(2)

for col, asset in zip([col1, col2], ["BTC/USD", "GOLD (XAU/USD)"]):
    with col:
        st.subheader(asset)
        try:
            data = get_data(asset)
            price, rsi, sig, sl, tp = check_signal(data, asset)
            st.metric(label="Live Price", value=f"${price}")
            st.write(f"**RSI (14):** {rsi}")
            st.info(f"**Status:** {sig}")
            if sl != 0:
                st.write(f"🛑 **Stop-Loss:** ${sl} | 🎯 **Target:** ${tp}")
            st.line_chart(data.set_index(data.columns[0])["close"].tail(40))
        except Exception as e:
            st.error(f"Data load error: {e}")

if st.button("🔄 Refresh Now"):
    st.rerun()
