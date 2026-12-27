
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# पेज की सेटिंग
st.set_page_config(page_title="Live Pro Trading Terminal", layout="wide")
st.title("📊 Live 15m Trading Terminal (BTC & Gold)")

# डेटा और इंडिकेटर निकालने का फंक्शन
def get_market_data(symbol):
    df = yf.download(symbol, period="2d", interval="15m", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # EMA कैलकुलेशन (9 और 21)
    df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()
    
    # RSI कैलकुलेशन (14)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    return df

# सिग्नल तय करने का लॉजिक
def analyze_signal(df):
    last = df.iloc[-1]
    prev = df.iloc[-2]
    
    price = float(last['Close'])
    ema9 = float(last['EMA_9'])
    ema21 = float(last['EMA_21'])
    rsi = float(last['RSI'])
    change = ((price - float(prev['Close'])) / float(prev['Close'])) * 100

    if ema9 > ema21 and rsi > 52:
        signal = "🟢 STRONG BUY (Uptrend)"
        color = "green"
    elif ema9 < ema21 and rsi < 48:
        signal = "🔴 STRONG SELL (Downtrend)"
        color = "red"
    else:
        signal = "🟡 WAIT (Sideways / Consolidation)"
        color = "orange"
        
    return price, change, ema9, ema21, rsi, signal, color

# चार्ट बनाने का फंक्शन
def plot_chart(df, title):
    df_recent = df.tail(40) # आखिरी 40 कैंडल्स
    fig = go.Figure()
    
    # कैंडलस्टिक
    fig.add_trace(go.Candlestick(
        x=df_recent.index,
        open=df_recent['Open'], high=df_recent['High'],
        low=df_recent['Low'], close=df_recent['Close'],
        name="Price"
    ))
    # EMA लाइन्स
    fig.add_trace(go.Scatter(x=df_recent.index, y=df_recent['EMA_9'], line=dict(color='blue', width=1.5), name='EMA 9'))
    fig.add_trace(go.Scatter(x=df_recent.index, y=df_recent['EMA_21'], line=dict(color='orange', width=1.5), name='EMA 21'))
    
    fig.update_layout(title=title, xaxis_rangeslider_visible=False, height=350, margin=dict(l=10, r=10, t=40, b=10))
    return fig

# रीफ़्रेश बटन
if st.button("🔄 Refresh Live Market Data"):
    st.rerun()

st.caption(f"Last Updated: {datetime.now().strftime('%H:%M:%S')}")

# दो कॉलम या टैब्स में डेटा दिखाना
tab1, tab2 = st.tabs(["🪙 BTC/USD", "🥇 GOLD (XAU/USD)"])

with tab1:
    try:
        btc_df = get_market_data("BTC-USD")
        price, change, ema9, ema21, rsi, signal, color = analyze_signal(btc_df)
        
        col1, col2, col3 = st.columns(3)
        col1.metric("BTC Live Price", f"${price:,.2f}", f"{change:.2f}%")
        col2.metric("RSI (14)", f"{rsi:.1f}", "Overbought >70 | Oversold <30")
        col3.metric("EMA 9 vs 21", f"${ema9:,.0f}", f"EMA21: ${ema21:,.0f}")
        
        st.subheader(f"Signal: :{color}[{signal}]")
        st.plotly_chart(plot_chart(btc_df, "BTC/USD 15-Minute Chart"), use_container_width=True)
    except Exception as e:
        st.error(f"BTC डेटा लोड करने में समस्या: {e}")

with tab2:
    try:
        # Gold Spot/Futures के लिए GC=F का उपयोग
        gold_df = get_market_data("GC=F")
        price, change, ema9, ema21, rsi, signal, color = analyze_signal(gold_df)
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Gold Live Price", f"${price:,.2f}", f"{change:.2f}%")
        col2.metric("RSI (14)", f"{rsi:.1f}", "Overbought >70 | Oversold <30")
        col3.metric("EMA 9 vs 21", f"${ema9:,.1f}", f"EMA21: ${ema21:,.1f}")
        
        st.subheader(f"Signal: :{color}[{signal}]")
        st.plotly_chart(plot_chart(gold_df, "Gold (XAU/USD) 15-Minute Chart"), use_container_width=True)
    except Exception as e:
        st.error(f"Gold डेटा लोड करने में समस्या: {e}")
