
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import date, timedelta

st.set_page_config(
    page_title="MiniQuant | Quantitative Trading",
    page_icon="📈",
    layout="wide"
)

# ---------- Style ----------
st.markdown("""
<style>
.main {background-color: #f6f8fc;}
[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 10px;
    border: 1px solid #e5e9f0;
}
</style>
""", unsafe_allow_html=True)

# ---------- Demo market data ----------


@st.cache_data(ttl=3600)
def get_market_data(symbol):
    import yfinance as yf

    df = yf.download(
        symbol,
        period="2y",
        interval="1d",
        auto_adjust=True,
        progress=False,
        threads=False
    )

    if df.empty:
        raise ValueError(
            f"No historical market data available for {symbol}."
        )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.dropna(subset=["Close"])

    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing market data fields: {missing}"
        )

    if len(df) < 60:
        raise ValueError(
            "Insufficient historical data for strategy analysis."
        )

    if not df.index.is_monotonic_increasing:
        df = df.sort_index()

    return df




# ---------- Account Configuration ----------
INITIAL_CAPITAL = 100000.0

# Simplified A-share trading rules
LOT_SIZE = 100
COMMISSION_RATE = 0.0003
MIN_COMMISSION = 5.0
STAMP_TAX_RATE = 0.0005

# ---------- Session State ----------
if "cash" not in st.session_state:
    st.session_state.cash = INITIAL_CAPITAL

if "holdings" not in st.session_state:
    st.session_state.holdings = {}

if "trades" not in st.session_state:
    st.session_state.trades = []

if "avg_costs" not in st.session_state:
    st.session_state.avg_costs = {}

if "realized_pnl" not in st.session_state:
    st.session_state.realized_pnl = 0.0

if "total_fees" not in st.session_state:
    st.session_state.total_fees = 0.0


# ---------- Sidebar ----------
st.sidebar.title("📈 MiniQuant")
st.sidebar.caption("Quantitative Trading Platform")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Market Data", "Trading", "Quant Strategies",
     "Backtesting", "Portfolio"]
)
st.sidebar.divider()
st.sidebar.metric("Available Cash", f"¥{st.session_state.cash:,.2f}")
st.sidebar.caption("SIMULATION MODE · No real money involved")

# ---------- Header ----------
st.title("📈 MiniQuant")
st.caption("A Simple Quantitative Trading Platform")
st.info("This platform is for educational purposes and simulated trading only.")

symbol = st.sidebar.text_input("Stock Symbol", "600519.SS").strip().upper()
if not symbol:
    symbol = "600519.SS"


try:
    df = get_market_data(symbol)
    st.caption(
        "Data Source: Yahoo Finance | "
        "Historical Daily Data | "
        f"Last Available Date: {df.index[-1].date()}"
    )
except Exception as e:
    st.error(f"Market data unavailable: {e}")
    st.info(
        "Please check the stock symbol or try again later. "
        "No simulated market data is being used."
    )
    st.stop()


close = df["Close"].squeeze().astype(float)
current_price = float(close.iloc[-1])

df["MA5"] = close.rolling(5).mean()
df["MA20"] = close.rolling(20).mean()
df["MA60"] = close.rolling(60).mean()

# ---------- Chart function ----------
def price_chart(data, show_ma=True):
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=data.index,
        open=data["Open"],
        high=data["High"],
        low=data["Low"],
        close=data["Close"],
        name="Price"
    ))
    if show_ma:
        for col, color in [
            ("MA5", "#2563eb"),
            ("MA20", "#f59e0b"),
            ("MA60", "#16a34a")
        ]:
            fig.add_trace(go.Scatter(
                x=data.index, y=data[col],
                name=col, line=dict(width=1.5, color=color)
            ))
    fig.update_layout(
        height=480,
        xaxis_rangeslider_visible=False,
        template="plotly_white",
        margin=dict(l=10, r=10, t=30, b=10)
    )
    return fig

# ---------- Dashboard ----------
if page == "Dashboard":
    st.subheader("Market Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Latest Price", f"¥{current_price:.2f}")
    change = float(close.iloc[-1] / close.iloc[-2] - 1) * 100
    c2.metric("Daily Change", f"{change:.2f}%")
    c3.metric("MA5", f"{df['MA5'].iloc[-1]:.2f}")
    c4.metric("MA20", f"{df['MA20'].iloc[-1]:.2f}")

    st.subheader(f"{symbol} Price Chart")
    st.plotly_chart(price_chart(df.tail(180)), use_container_width=True)

    st.subheader("Platform Modules")
    a, b, c = st.columns(3)
    a.info("📊 Market Data\n\nView historical stock prices.")
    b.info("🤖 Quant Strategies\n\nGenerate trading signals.")
    c.info("💼 Portfolio\n\nManage simulated assets.")

# ---------- Market Data ----------
elif page == "Market Data":
    st.subheader("Market Data Center")
    st.write(f"Selected Stock: **{symbol}**")
    st.metric("Latest Closing Price", f"¥{current_price:.2f}")
    st.plotly_chart(price_chart(df.tail(250)), use_container_width=True)
    st.subheader("Historical Data")
    st.dataframe(df.tail(30).sort_index(ascending=False),
                 use_container_width=True)

# ---------- Trading ----------
elif page == "Trading":
    st.subheader("Simulated Trading")
    st.metric("Current Price", f"¥{current_price:.2f}")
    left, right = st.columns(2)

    with left:
        st.markdown("### Buy")
        buy_qty = st.number_input("Buy Quantity", min_value=1,
                                  value=100, step=100, key="buy_qty")
        if st.button("Buy Stock", use_container_width=True):
            cost = buy_qty * current_price
            if cost <= st.session_state.cash:
                old = st.session_state.holdings.get(symbol, 0)
                st.session_state.holdings[symbol] = old + buy_qty
                st.session_state.cash -= cost
                st.session_state.trades.append({
                    "Time": str(pd.Timestamp.now()),
                    "Symbol": symbol, "Side": "BUY",
                    "Quantity": buy_qty, "Price": current_price
                })
                st.success("Buy order executed successfully!")
                st.rerun()
            else:
                st.error("Insufficient cash balance.")

    with right:
        st.markdown("### Sell")
        held = st.session_state.holdings.get(symbol, 0)
        st.write(f"Available Shares: **{held}**")
        sell_qty = st.number_input("Sell Quantity", min_value=1,
                                   value=100, step=100, key="sell_qty")
        if st.button("Sell Stock", use_container_width=True):
            if sell_qty <= held:
                st.session_state.holdings[symbol] -= sell_qty
                st.session_state.cash += sell_qty * current_price
                st.session_state.trades.append({
                    "Time": str(pd.Timestamp.now()),
                    "Symbol": symbol, "Side": "SELL",
                    "Quantity": sell_qty, "Price": current_price
                })
                st.success("Sell order executed successfully!")
                st.rerun()
            else:
                st.error("Insufficient shares.")

    st.caption("Trading is simulated at the latest available closing price.")

    if st.session_state.trades:
        st.subheader("Recent Orders")
        st.dataframe(pd.DataFrame(st.session_state.trades),
                     use_container_width=True)

# ---------- Strategies ----------
elif page == "Quant Strategies":
    st.subheader("Quantitative Strategy Center")
    strategy = st.selectbox(
        "Select Strategy",
        ["Moving Average Crossover", "RSI Strategy", "MACD Strategy"]
    )

    result = df.copy()
    if strategy == "Moving Average Crossover":
        result["Signal"] = np.where(
            result["MA5"] > result["MA20"], 1, -1
        )
        st.write("Buy when MA5 crosses above MA20; sell when it crosses below.")
    elif strategy == "RSI Strategy":
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        result["RSI"] = 100 - (100 / (1 + rs))
        result["Signal"] = np.where(
            result["RSI"] < 30, 1,
            np.where(result["RSI"] > 70, -1, 0)
        )
        st.write("Buy below RSI 30; sell above RSI 70.")
        st.line_chart(result["RSI"])
    else:
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        result["MACD"] = ema12 - ema26
        result["Signal Line"] = result["MACD"].ewm(
            span=9, adjust=False
        ).mean()
        result["Signal"] = np.where(
            result["MACD"] > result["Signal Line"], 1, -1
        )
        st.write("Buy when MACD crosses above its signal line.")
        st.line_chart(result[["MACD", "Signal Line"]])

    latest = int(result["Signal"].iloc[-1])
    if latest == 1:
        st.success("Latest Signal: BUY")
    elif latest == -1:
        st.error("Latest Signal: SELL")
    else:
        st.info("Latest Signal: HOLD")

    st.dataframe(result.tail(20), use_container_width=True)

# ---------- Backtesting ----------
elif page == "Backtesting":
    st.subheader("Historical Strategy Backtesting")
    short = st.slider("Short MA", 3, 30, 5)
    long = st.slider("Long MA", 10, 100, 20)
    capital = st.number_input("Initial Capital (¥)",
                              min_value=1000, value=100000, step=10000)

    if short >= long:
        st.warning("Short MA must be smaller than Long MA.")
    else:
        prices = close.copy()
        ma_short = prices.rolling(short).mean()
        ma_long = prices.rolling(long).mean()
        signal = (ma_short > ma_long).astype(int)
        position = signal.shift(1).fillna(0)
        daily_return = prices.pct_change().fillna(0)
        strategy_return = position * daily_return
        equity = capital * (1 + strategy_return).cumprod()
        benchmark = capital * (1 + daily_return).cumprod()

        total_return = equity.iloc[-1] / capital - 1
        benchmark_return = benchmark.iloc[-1] / capital - 1
        drawdown = equity / equity.cummax() - 1
        max_dd = drawdown.min()
        annual_return = (equity.iloc[-1] / capital) ** (
            252 / max(len(equity), 1)
        ) - 1

        x1, x2, x3, x4 = st.columns(4)
        x1.metric("Total Return", f"{total_return:.2%}")
        x2.metric("Annualized Return", f"{annual_return:.2%}")
        x3.metric("Maximum Drawdown", f"{max_dd:.2%}")
        x4.metric("Buy & Hold Return", f"{benchmark_return:.2%}")

        chart = go.Figure()
        chart.add_trace(go.Scatter(
            x=equity.index, y=equity, name="MA Strategy"
        ))
        chart.add_trace(go.Scatter(
            x=benchmark.index, y=benchmark, name="Buy & Hold"
        ))
        chart.update_layout(template="plotly_white", height=450)
        st.plotly_chart(chart, use_container_width=True)

        st.caption("Backtest assumes next-day execution, without transaction costs or slippage. Past performance does not guarantee future results.")

# ---------- Portfolio ----------
elif page == "Portfolio":
    st.subheader("My Investment Portfolio")
    holdings = st.session_state.holdings
    market_value = 0
    rows = []

    for stock, quantity in holdings.items():
        stock_data = get_market_data(stock)
        price = float(stock_data["Close"].iloc[-1])
        value = price * quantity
        market_value += value
        rows.append({
            "Symbol": stock,
            "Quantity": quantity,
            "Latest Price": round(price, 2),
            "Market Value": round(value, 2)
        })

    total_assets = st.session_state.cash + market_value
    initial = 100000
    col1, col2, col3 = st.columns(3)
    col1.metric("Cash", f"¥{st.session_state.cash:,.2f}")
    col2.metric("Market Value", f"¥{market_value:,.2f}")
    col3.metric("Total Assets", f"¥{total_assets:,.2f}",
                f"{(total_assets/initial-1)*100:.2f}%")

    st.subheader("Current Holdings")
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
    else:
        st.info("No holdings yet. Go to Trading to buy stocks.")

    st.subheader("Transaction History")
    if st.session_state.trades:
        st.dataframe(pd.DataFrame(st.session_state.trades),
                     use_container_width=True)
    else:
        st.info("No transactions yet.")

st.sidebar.divider()
st.sidebar.caption("MiniQuant v1.0 | Academic Project")
