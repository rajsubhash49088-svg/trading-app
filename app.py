
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="Pro Candlestick 15m Predictor", layout="wide")
st.title("🕯️ Live Candlestick Chart & Next 15m Range")

def get_market_data(symbol):
    df = yf.download(symbol, period="2d", interval="15m", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()
    
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    df['ATR'] = np.max(ranges, axis=1).rolling(14).mean()
    
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['RSI'] = 100 - (100 / (1 + (gain / loss)))
    
    return df

def predict_next_15m(df):
    last = df.iloc[-1]
    price = float(last['Close'])
    ema9 = float(last['EMA_9'])
    ema21 = float(last['EMA_21'])
    atr = float(last['ATR'])
    rsi = float(last['RSI'])
    
    if ema9 > ema21 and rsi > 52:
        direction = "🟢 ऊपर (Bullish)"
        color = "green"
        est_low = price - (atr * 0.35)
        est_high = price + (atr * 1.1)
        est_close = price + (atr * 0.65)
    elif ema9 < ema21 and rsi < 48:
        direction = "🔴 नीचे (Bearish)"
        color = "red"
        est_low = price - (atr * 1.1)
        est_high = price + (atr * 0.35)
        est_close = price - (atr * 0.65)
    else:
        direction = "🟡 साइडवेज (Sideways)"
        color = "orange"
        est_low = price - (atr * 0.6)
        est_high = price + (atr * 0.6)
        est_close = price
        
    return price, direction, color, est_low, est_high, est_close

def plot_candlestick(df, title, est_low, est_high, est_close):
    df_recent = df.tail(35).copy()
    last_time = df_recent.index[-1]
    next_time = last_time + timedelta(minutes=15)
    current_price = float(df_recent['Close'].iloc[-1])

    fig = go.Figure()

    # असली लाइव कैंडल्स (हरी और लाल)
    fig.add_trace(go.Candlestick(
        x=df_recent.index,
        open=df_recent['Open'],
        high=df_recent['High'],
        low=df_recent['Low'],
        close=df_recent['Close'],
        increasing_line_color='#00ff88',
        decreasing_line_color='#ff3366',
        name="Live Candles"
    ))

    # अगले 15 मिनट की अनुमानित कैंडल (पीले/सफेद बॉर्डर के साथ)
    fig.add_trace(go.Candlestick(
        x=[next_time],
        open=[current_price],
        high=[est_high],
        low=[est_low],
        close=[est_close],
        increasing_line_color='#ffd700',
        decreasing_line_color='#ffd700',
        name="Next 15m Est. Candle"
    ))

    # EMA लाइन्स
    fig.add_trace(go.Scatter(x=df_recent.index, y=df_recent['EMA_9'], line=dict(color='#00bfff', width=1.5), name='EMA 9'))
    fig.add_trace(go.Scatter(x=df_recent.index, y=df_recent['EMA_21'], line=dict(color='#ff9900', width=1.5), name='EMA 21'))

    # हाई और लो रेंज की लाइन
    fig.add_hline(y=est_high, line_dash="dot", line_color="#00ff88", annotation_text=f"Est. High: {est_high:,.2f}")
    fig.add_hline(y=est_low, line_dash="dot", line_color="#ff3366", annotation_text=f"Est. Low: {est_low:,.2f}")

    fig.update_layout(
        title=title,
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        height=450,
        margin=dict(l=10, r=10, t=40, b=10)
    )
    return fig

if st.button("🔄 Refresh Candlestick Chart"):
    st.rerun()

tab1, tab2 = st.tabs(["🪙 BTC/USD (Live)", "🥇 GOLD / XAUUSD"])

with tab1:
    try:
        btc_df = get_market_data("BTC-USD")
        price, direction, color, est_low, est_high, est_close = predict_next_15m(btc_df)
        
        c1, c2, c3 = st.columns(3)
        c1.metric("BTC Live Price", f"${price:,.2f}")
        c2.metric("दिशा (15m Trend)", direction)
        c3.metric("कहाँ से कहाँ तक (Next 15m)", f"${est_low:,.0f} → ${est_high:,.0f}")
        
        st.plotly_chart(plot_candlestick(btc_df, "BTC/USD 15m Candlestick Chart (आखिरी पीली कैंडल अगले 15m का अनुमान है)", est_low, est_high, est_close), use_container_width=True)
    except Exception as e:
        st.error(f"Error: {e}")

with tab2:
    try:
        gold_df = get_market_data("GC=F")
        price, direction, color, est_low, est_high, est_close = predict_next_15m(gold_df)
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Gold Price", f"${price:,.2f}")
        c2.metric("दिशा (15m Trend)", direction)
        c3.metric("कहाँ से कहाँ तक (Next 15m)", f"${est_low:,.1f} → ${est_high:,.1f}")
        
        st.plotly_chart(plot_candlestick(gold_df, "Gold 15m Candlestick Chart (आखिरी पीली कैंडल अगले 15m का अनुमान है)", est_low, est_high, est_close), use_container_width=True)
    except Exception as e:
        st.error(f"Error: {e}")
