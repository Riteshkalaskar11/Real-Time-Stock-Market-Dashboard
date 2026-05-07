# 📈 StockPulse — Real-Time Stock Market Dashboard

A clean, modern stock market dashboard built with **Streamlit**, **Plotly**, and the **Alpha Vantage API**.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the dashboard
```bash
streamlit run stock_dashboard.py
```

### 3. Open in browser
Streamlit will automatically open `http://localhost:8501`

---

## 🔑 API Key (Optional)

The dashboard works out-of-the-box with **demo/simulated data**.  
For live prices, get a **free API key** from [alphavantage.co](https://www.alphavantage.co/support/#api-key) and paste it in the sidebar.

> ⚠️ Free tier limit: **25 requests/day** — selecting 5 stocks uses ~10 requests.

---

## ✨ Features

| Feature | Details |
|---|---|
| **Live Quotes** | Price, change %, high, low, volume |
| **Candlestick Chart** | OHLC with 20-period MA overlay |
| **Volume Bars** | Color-coded below the candlestick |
| **Sparklines** | Tiny trend lines on each metric card |
| **Comparison Chart** | Relative % performance across stocks |
| **Indicators Table** | RSI(14), MA5, MA20, VWAP |
| **Auto-Refresh** | Toggle 30-second auto-refresh |
| **Demo Mode** | Works without any API key |

---

## 🛠 Tech Stack

- **Streamlit** — UI framework
- **Plotly** — Interactive charts (candlestick, line, bar)
- **Pandas** — Data manipulation & indicator calculation
- **Requests** — Alpha Vantage REST API calls

---

## 📁 Project Structure

```
stock_dashboard.py   ← Main application (single file)
requirements.txt     ← Python dependencies
README.md            ← This file
```

---

## 💡 Internship Tips

- The `fetch_quote()` and `fetch_intraday()` functions show clean API integration patterns
- `demo_quote()` / `demo_intraday()` show how to mock data for testing
- RSI, VWAP, and moving averages are computed with pure Pandas — great to explain in interviews
- The Plotly subplot pattern (candlestick + volume) is a common real-world requirement
