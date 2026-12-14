import streamlit as st
import yfinance as yf

# ฐานข้อมูลสินทรัพย์ตามขอบเขตโปรเจกต์ (10 สินทรัพย์หลัก)
ASSET_CATALOG = {
    "AAPL (Apple - Tech)": "AAPL",
    "MSFT (Microsoft - Tech)": "MSFT",
    "NVDA (NVIDIA - Tech)": "NVDA",
    "GOOGL (Alphabet - Tech)": "GOOGL",
    "AMZN (Amazon - Tech)": "AMZN",
    "META (Meta - Tech)": "META",
    "TSLA (Tesla - Tech)": "TSLA",
    "XLV (Healthcare ETF - การแพทย์)": "XLV",
    "XLI (Industrials ETF - อุตสาหกรรม)": "XLI",
    "GLD (SPDR Gold Shares - ทองคำ)": "GLD",
}

# ชุดพอร์ตสำเร็จรูป (Quick Presets)
PRESETS = {
    "balanced": [
        "NVDA (NVIDIA - Tech)",
        "GOOGL (Alphabet - Tech)",
        "MSFT (Microsoft - Tech)",
        "XLV (Healthcare ETF - การแพทย์)",
        "GLD (SPDR Gold Shares - ทองคำ)",
    ],
    "tech": [
        "AAPL (Apple - Tech)",
        "MSFT (Microsoft - Tech)",
        "NVDA (NVIDIA - Tech)",
        "GOOGL (Alphabet - Tech)",
        "AMZN (Amazon - Tech)",
        "META (Meta - Tech)",
        "TSLA (Tesla - Tech)",
    ],
    "defensive": [
        "MSFT (Microsoft - Tech)",
        "XLV (Healthcare ETF - การแพทย์)",
        "XLI (Industrials ETF - อุตสาหกรรม)",
        "GLD (SPDR Gold Shares - ทองคำ)",
    ],
}


@st.cache_data(ttl=3600)
def load_and_align_data(ticker_list, start, end):
    """ดึงข้อมูลราคาปิดจาก Yahoo Finance และปรับเทียบวันที่ให้ตรงกัน"""
    raw = yf.download(
        ticker_list, start=start, end=end, progress=False, threads=False
    )["Close"]
    raw = raw.dropna(axis=1, how="all")
    return raw.dropna()