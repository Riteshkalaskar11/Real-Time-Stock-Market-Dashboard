import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import requests
import time
from datetime import datetime, timedelta
import random

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="StockPulse Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

/* Base */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
.stApp {
    background: #0d0f14;
    color: #e2e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #111318 !important;
    border-right: 1px solid #1e2330;
}
[data-testid="stSidebar"] * { color: #cbd5e1 !important; }

/* Metric cards */
.metric-card {
    background: linear-gradient(135deg, #151821 0%, #1a1f2e 100%);
    border: 1px solid #232840;
    border-radius: 14px;
    padding: 20px 24px;
    margin-bottom: 8px;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, #3b82f6, #06b6d4);
}
.metric-card.positive::before { background: linear-gradient(90deg, #10b981, #06b6d4); }
.metric-card.negative::before { background: linear-gradient(90deg, #ef4444, #f97316); }

.metric-label {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: #64748b;
    margin-bottom: 6px;
}
.metric-value {
    font-family: 'Space Mono', monospace;
    font-size: 26px;
    font-weight: 700;
    color: #f1f5f9;
    line-height: 1;
}
.metric-change {
    font-family: 'Space Mono', monospace;
    font-size: 13px;
    margin-top: 6px;
}
.positive-text { color: #10b981; }
.negative-text { color: #ef4444; }
.neutral-text   { color: #64748b; }

/* Section heading */
.section-title {
    font-family: 'Space Mono', monospace;
    font-size: 12px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #3b82f6;
    margin: 24px 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid #1e2330;
}

/* Header banner */
.header-banner {
    background: linear-gradient(135deg, #0f1724 0%, #111827 50%, #0f172a 100%);
    border: 1px solid #1e2d45;
    border-radius: 16px;
    padding: 24px 32px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.header-title {
    font-family: 'Space Mono', monospace;
    font-size: 28px;
    font-weight: 700;
    background: linear-gradient(90deg, #3b82f6, #06b6d4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.header-subtitle { color: #64748b; font-size: 13px; margin-top: 4px; }
.live-badge {
    background: rgba(16,185,129,0.15);
    border: 1px solid rgba(16,185,129,0.4);
    color: #10b981;
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    letter-spacing: 1px;
    padding: 6px 14px;
    border-radius: 20px;
}

/* Plotly chart bg */
.js-plotly-plot .plotly .main-svg { background: transparent !important; }

/* Hide Streamlit branding */
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Alpha Vantage helpers ──────────────────────────────────────────────────────
ALPHA_VANTAGE_BASE = "https://www.alphavantage.co/query"

def fetch_quote(symbol: str, api_key: str) -> dict | None:
    """Fetch real-time quote from Alpha Vantage."""
    try:
        r = requests.get(ALPHA_VANTAGE_BASE, params={
            "function": "GLOBAL_QUOTE",
            "symbol": symbol,
            "apikey": api_key,
        }, timeout=8)
        data = r.json().get("Global Quote", {})
        if not data:
            return None
        return {
            "price":  float(data.get("05. price", 0)),
            "open":   float(data.get("02. open", 0)),
            "high":   float(data.get("03. high", 0)),
            "low":    float(data.get("04. low", 0)),
            "volume": int(data.get("06. volume", 0)),
            "change": float(data.get("09. change", 0)),
            "change_pct": data.get("10. change percent", "0%").replace("%", ""),
        }
    except Exception:
        return None

def fetch_intraday(symbol: str, api_key: str) -> pd.DataFrame:
    """Fetch intraday 5-min data from Alpha Vantage."""
    try:
        r = requests.get(ALPHA_VANTAGE_BASE, params={
            "function": "TIME_SERIES_INTRADAY",
            "symbol": symbol,
            "interval": "5min",
            "outputsize": "compact",
            "apikey": api_key,
        }, timeout=10)
        ts = r.json().get("Time Series (5min)", {})
        if not ts:
            return pd.DataFrame()
        rows = []
        for t, v in ts.items():
            rows.append({
                "datetime": pd.to_datetime(t),
                "open":   float(v["1. open"]),
                "high":   float(v["2. high"]),
                "low":    float(v["3. low"]),
                "close":  float(v["4. close"]),
                "volume": int(v["5. volume"]),
            })
        df = pd.DataFrame(rows).sort_values("datetime").reset_index(drop=True)
        return df
    except Exception:
        return pd.DataFrame()

# ── Demo data (used when no API key / rate limited) ───────────────────────────
DEMO_PRICES = {
    "AAPL": 189.5, "MSFT": 415.2, "GOOGL": 175.8,
    "AMZN": 196.3, "TSLA": 248.9, "NVDA": 875.4,
    "META": 512.7, "NFLX": 632.1,
}

def demo_quote(symbol: str) -> dict:
    base = DEMO_PRICES.get(symbol, 100.0)
    change = round(random.uniform(-8, 8), 2)
    price  = round(base + change + random.uniform(-2, 2), 2)
    pct    = round((change / base) * 100, 2)
    return {
        "price":  price,
        "open":   round(base + random.uniform(-3, 3), 2),
        "high":   round(price + random.uniform(1, 6), 2),
        "low":    round(price - random.uniform(1, 6), 2),
        "volume": random.randint(8_000_000, 80_000_000),
        "change": change,
        "change_pct": str(pct),
    }

def demo_intraday(symbol: str) -> pd.DataFrame:
    base  = DEMO_PRICES.get(symbol, 100.0)
    now   = datetime.now().replace(second=0, microsecond=0)
    start = now - timedelta(hours=6)
    times = pd.date_range(start, now, freq="5min")
    prices = [base]
    for _ in range(len(times) - 1):
        prices.append(round(prices[-1] + random.uniform(-1.5, 1.5), 2))
    rows = []
    for t, p in zip(times, prices):
        rows.append({
            "datetime": t,
            "open":  round(p - random.uniform(0, 0.5), 2),
            "high":  round(p + random.uniform(0, 1.2), 2),
            "low":   round(p - random.uniform(0, 1.2), 2),
            "close": p,
            "volume": random.randint(100_000, 900_000),
        })
    return pd.DataFrame(rows)

# ── Chart builders ─────────────────────────────────────────────────────────────
CHART_BG    = "#0d0f14"
GRID_COLOR  = "#1e2330"
TEXT_COLOR  = "#94a3b8"
ACCENT_BLUE = "#3b82f6"
ACCENT_CYAN = "#06b6d4"

def candlestick_chart(df: pd.DataFrame, symbol: str) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        row_heights=[0.75, 0.25], vertical_spacing=0.02)

    fig.add_trace(go.Candlestick(
        x=df["datetime"], open=df["open"], high=df["high"],
        low=df["low"], close=df["close"],
        increasing_line_color="#10b981", decreasing_line_color="#ef4444",
        increasing_fillcolor="rgba(16,185,129,0.25)",
        decreasing_fillcolor="rgba(239,68,68,0.25)",
        name="OHLC",
    ), row=1, col=1)

    # 20-period MA
    if len(df) >= 20:
        df["ma20"] = df["close"].rolling(20).mean()
        fig.add_trace(go.Scatter(
            x=df["datetime"], y=df["ma20"],
            line=dict(color=ACCENT_CYAN, width=1.5, dash="dot"),
            name="MA20",
        ), row=1, col=1)

    # Volume bars
    colors = ["rgba(16,185,129,0.6)" if c >= o else "rgba(239,68,68,0.6)"
              for c, o in zip(df["close"], df["open"])]
    fig.add_trace(go.Bar(
        x=df["datetime"], y=df["volume"],
        marker_color=colors, name="Volume", showlegend=False,
    ), row=2, col=1)

    axis_style = dict(gridcolor=GRID_COLOR, color=TEXT_COLOR,
                      showline=False, tickfont=dict(size=10))
    fig.update_layout(
        paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
        margin=dict(l=0, r=0, t=10, b=0),
        xaxis_rangeslider_visible=False,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT_COLOR, size=11)),
        height=440,
    )
    fig.update_xaxes(**axis_style)
    fig.update_yaxes(**axis_style)
    return fig

def sparkline(prices: list, positive: bool) -> go.Figure:
    color = "#10b981" if positive else "#ef4444"
    fill  = "rgba(16,185,129,0.15)" if positive else "rgba(239,68,68,0.15)"
    fig   = go.Figure(go.Scatter(
        y=prices, mode="lines",
        line=dict(color=color, width=2),
        fill="tozeroy", fillcolor=fill,
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=0, b=0), height=50,
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        showlegend=False,
    )
    return fig

def multi_line_chart(data: dict) -> go.Figure:
    palette = [ACCENT_BLUE, ACCENT_CYAN, "#10b981", "#f59e0b",
               "#a855f7", "#ef4444", "#f97316", "#ec4899"]
    fig = go.Figure()
    for i, (sym, df) in enumerate(data.items()):
        if df.empty:
            continue
        pct = ((df["close"] - df["close"].iloc[0]) / df["close"].iloc[0]) * 100
        fig.add_trace(go.Scatter(
            x=df["datetime"], y=pct.round(2),
            name=sym, mode="lines",
            line=dict(color=palette[i % len(palette)], width=2),
        ))
    axis_style = dict(gridcolor=GRID_COLOR, color=TEXT_COLOR,
                      showline=False, tickfont=dict(size=10))
    fig.update_layout(
        paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT_COLOR, size=11),
                    orientation="h", y=1.08),
        margin=dict(l=0, r=0, t=30, b=0), height=320,
        yaxis_ticksuffix="%",
    )
    fig.update_xaxes(**axis_style)
    fig.update_yaxes(**axis_style)
    return fig

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    api_key = st.text_input(
        "Alpha Vantage API Key",
        type="password",
        placeholder="Leave blank for demo data",
        help="Get a free key at alphavantage.co",
    )
    use_demo = not bool(api_key.strip())
    if use_demo:
        st.info("🔮 Running with **demo data**. Enter an API key for live prices.")

    st.markdown("---")
    all_symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "NFLX"]
    selected = st.multiselect(
        "Select Stocks",
        options=all_symbols,
        default=["AAPL", "MSFT", "TSLA"],
        max_selections=5,
    )
    if not selected:
        selected = ["AAPL"]

    primary = st.selectbox("Primary Chart Symbol", options=selected)

    st.markdown("---")
    chart_type = st.radio("Chart Type", ["Candlestick", "Line"], horizontal=True)
    auto_refresh = st.toggle("Auto-Refresh (30s)", value=False)

    st.markdown("---")
    st.markdown(
        "<div style='font-size:11px;color:#475569;'>"
        "Free API tier: 25 requests/day.<br>"
        "Demo mode uses simulated data.</div>",
        unsafe_allow_html=True,
    )

# ── Auto refresh ───────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(30)
    st.rerun()

# ── Fetch data ─────────────────────────────────────────────────────────────────
quotes    = {}
intradays = {}
for sym in selected:
    if use_demo:
        quotes[sym]    = demo_quote(sym)
        intradays[sym] = demo_intraday(sym)
    else:
        q = fetch_quote(sym, api_key.strip())
        quotes[sym]    = q if q else demo_quote(sym)
        intradays[sym] = fetch_intraday(sym, api_key.strip())
        if intradays[sym].empty:
            intradays[sym] = demo_intraday(sym)
        time.sleep(0.3)   # be gentle with free tier

# ── Header ─────────────────────────────────────────────────────────────────────
now_str = datetime.now().strftime("%b %d, %Y  %H:%M:%S")
st.markdown(f"""
<div class="header-banner">
  <div>
    <div class="header-title">📈 StockPulse</div>
    <div class="header-subtitle">Real-Time Market Dashboard &nbsp;·&nbsp; {now_str}</div>
  </div>
  <div class="live-badge">{'● DEMO MODE' if use_demo else '● LIVE'}</div>
</div>
""", unsafe_allow_html=True)

# ── Metric cards ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Market Overview</div>', unsafe_allow_html=True)
cols = st.columns(len(selected))
for col, sym in zip(cols, selected):
    q    = quotes[sym]
    pct  = float(q["change_pct"])
    pos  = pct >= 0
    cls  = "positive" if pos else "negative"
    sign = "▲" if pos else "▼"
    chg_cls = "positive-text" if pos else "negative-text"
    vol_fmt = f"{q['volume']:,.0f}"

    # tiny sparkline data from intraday close
    df_s = intradays[sym]
    spark_prices = df_s["close"].tolist() if not df_s.empty else [q["price"]] * 20

    with col:
        st.markdown(f"""
        <div class="metric-card {cls}">
          <div class="metric-label">{sym}</div>
          <div class="metric-value">${q['price']:,.2f}</div>
          <div class="metric-change {chg_cls}">{sign} {abs(pct):.2f}% &nbsp;(${abs(q['change']):.2f})</div>
          <div class="neutral-text" style="font-size:11px;margin-top:8px;">
            Vol: {vol_fmt} &nbsp;|&nbsp; H: ${q['high']:.2f} &nbsp;L: ${q['low']:.2f}
          </div>
        </div>
        """, unsafe_allow_html=True)
        st.plotly_chart(sparkline(spark_prices, pos),
                        use_container_width=True, config={"displayModeBar": False})

# ── Primary chart ──────────────────────────────────────────────────────────────
st.markdown(f'<div class="section-title">{primary} — Intraday Chart</div>',
            unsafe_allow_html=True)
df_primary = intradays[primary]
if not df_primary.empty:
    if chart_type == "Candlestick":
        st.plotly_chart(candlestick_chart(df_primary, primary),
                        use_container_width=True, config={"displayModeBar": False})
    else:
        fig_line = go.Figure(go.Scatter(
            x=df_primary["datetime"], y=df_primary["close"],
            mode="lines", line=dict(color=ACCENT_BLUE, width=2),
            fill="tozeroy", fillcolor="rgba(59,130,246,0.1)",
        ))
        fig_line.update_layout(
            paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
            margin=dict(l=0, r=0, t=10, b=0), height=380,
            xaxis=dict(gridcolor=GRID_COLOR, color=TEXT_COLOR, showline=False),
            yaxis=dict(gridcolor=GRID_COLOR, color=TEXT_COLOR, showline=False),
        )
        st.plotly_chart(fig_line, use_container_width=True,
                        config={"displayModeBar": False})

# ── Comparison chart ───────────────────────────────────────────────────────────
if len(selected) > 1:
    st.markdown('<div class="section-title">Relative Performance (%)</div>',
                unsafe_allow_html=True)
    st.plotly_chart(multi_line_chart(intradays),
                    use_container_width=True, config={"displayModeBar": False})

# ── Financial indicators table ─────────────────────────────────────────────────
st.markdown('<div class="section-title">Financial Indicators</div>',
            unsafe_allow_html=True)
rows = []
for sym in selected:
    q  = quotes[sym]
    df = intradays[sym]
    pct = float(q["change_pct"])
    # Compute simple indicators from intraday data
    if not df.empty and len(df) >= 14:
        delta  = df["close"].diff()
        gain   = delta.clip(lower=0).rolling(14).mean()
        loss   = (-delta.clip(upper=0)).rolling(14).mean()
        rs     = gain / loss.replace(0, 1e-9)
        rsi    = round((100 - 100 / (1 + rs)).iloc[-1], 1)
        ma5    = round(df["close"].rolling(5).mean().iloc[-1], 2)
        ma20   = round(df["close"].rolling(20).mean().iloc[-1], 2) if len(df) >= 20 else "—"
        vwap   = round((df["close"] * df["volume"]).cumsum().iloc[-1] /
                       df["volume"].cumsum().iloc[-1], 2)
    else:
        rsi, ma5, ma20, vwap = "—", "—", "—", "—"

    rows.append({
        "Symbol": sym,
        "Price":  f"${q['price']:.2f}",
        "Change": f"{'▲' if pct >= 0 else '▼'} {abs(pct):.2f}%",
        "Open":   f"${q['open']:.2f}",
        "High":   f"${q['high']:.2f}",
        "Low":    f"${q['low']:.2f}",
        "Volume": f"{q['volume']:,}",
        "RSI(14)": rsi,
        "MA5":    f"${ma5}" if isinstance(ma5, float) else ma5,
        "MA20":   f"${ma20}" if isinstance(ma20, float) else ma20,
        "VWAP":   f"${vwap}" if isinstance(vwap, float) else vwap,
    })

df_table = pd.DataFrame(rows)
st.dataframe(
    df_table,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Change": st.column_config.TextColumn("Change %"),
        "RSI(14)": st.column_config.TextColumn("RSI (14)"),
    },
)

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center;color:#334155;font-size:11px;margin-top:40px;
            padding-top:20px;border-top:1px solid #1e2330;'>
  StockPulse Dashboard &nbsp;·&nbsp; Built with Streamlit & Plotly &nbsp;·&nbsp;
  Data: Alpha Vantage (free tier)
</div>
""", unsafe_allow_html=True)
