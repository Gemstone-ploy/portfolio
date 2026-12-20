import streamlit as st
import psycopg2
import hashlib
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime

st.set_page_config(page_title="Stock Simulator", page_icon="📈", layout="wide")

if "lang" not in st.session_state:
    st.session_state.lang = "th"

LANG = {
    "th": {
        "app_heading": "💸 Stock Simulator",
        "login_subtitle": "จำลองการลงทุนหุ้นสหรัฐฯ รับเงินทดลอง $3,000 ทันทีเมื่อสมัครสมาชิก",
        "auth_login_tab": "เข้าสู่ระบบ (Login)",
        "auth_register_tab": "สร้างบัญชีใหม่ (Register)",
        "username": "Username",
        "password": "Password",
        "login_btn": "เข้าสู่ระบบ",
        "login_err": "Username หรือ Password ไม่ถูกต้อง",
        "reg_user": "ตั้งชื่อ Username (ภาษาอังกฤษ/ตัวเลข)",
        "reg_name": "ชื่อที่แสดงในโปรไฟล์ (Display Name)",
        "reg_email": "อีเมล (ไม่บังคับ)",
        "reg_pass": "ตั้งรหัสผ่าน (Password)",
        "reg_pass2": "ยืนยันรหัสผ่านอีกครั้ง",
        "reg_btn": "สร้างบัญชีและรับ $3,000",
        "reg_missing": "กรุณากรอก Username และ Password",
        "reg_mismatch": "รหัสผ่านทั้งสองช่องไม่ตรงกัน",
        "reg_success": "สร้างบัญชีสำเร็จ! คุณได้รับเงินตั้งต้น $3,000.00 สามารถเข้าสู่ระบบได้ทันที",
        "reg_exists": "Username นี้มีผู้ใช้งานแล้ว กรุณาใช้ชื่ออื่น",
        "db_err": "เชื่อมต่อฐานข้อมูล Neon ไม่สำเร็จ",
        "db_hint": "กรุณาตรวจสอบ Secrets ว่ามีค่า DATABASE_URL ถูกต้องและติดตั้ง psycopg2-binary แล้ว",
        "greeting": "สวัสดี",
        "net_worth": "พอร์ตรวม",
        "cash_avail": "เงินสดพร้อมใช้",
        "tab_explore": "สำรวจ & ซื้อขาย",
        "tab_assets": "สินทรัพย์ของฉัน",
        "tab_history": "รายการซื้อขาย",
        "tab_backtest": "Backtest",
        "tab_rank": "จัดอันดับ (Leaderboard)",
        "tab_me": "ฉัน (โปรไฟล์)",
        "watchlist": " รายการโปรดของฉัน (Watchlist)",
        "view_chart": "ดูกราฟ",
        "cat_label": "หมวดหมู่หุ้นแนะนำ",
        "cat_select": "เลือกหมวดหมู่หุ้นแนะนำ",
        "select_sym": "เลือก",
        "search_label": "ค้นหาชื่อย่อหุ้นสหรัฐฯ (เช่น AAPL, NVDA, META, KO, SPY)",
        "period_label": "ช่วงเวลากราฟ",
        "remove_fav": "ลบจากโปรด",
        "add_fav": "เพิ่มรายการโปรด",
        "last_price": "ราคาล่าสุด (USD)",
        "not_found": "ไม่พบข้อมูลหุ้น '{sym}' กรุณาลองค้นหาด้วยรหัสหุ้นอื่น",
        "trade_box": "ซื้อ / ขายหุ้น",
        "held_label": "ถืออยู่",
        "shares_unit": "หุ้น",
        "order_side": "ประเภทคำสั่ง",
        "buy_opt": "ซื้อ (Buy)",
        "sell_opt": "ขาย (Sell)",
        "buy_usd_lbl": "จำนวนเงินที่ต้องการซื้อ ($ USD)",
        "buy_sum_title": "สรุปคำสั่งซื้อ:",
        "buy_est_sh": "ได้รับประมาณ",
        "buy_rem_cash": "เงินสดคงเหลือหลังซื้อ:",
        "confirm_buy": "ยืนยันคำสั่งซื้อ",
        "no_cash": "เงินสดคงเหลือไม่ถึง $1.00",
        "sell_type_lbl": "เลือกรูปแบบการขาย",
        "sell_amt_opt": "ระบุจำนวนเงิน ($)",
        "sell_25_opt": "ขาย 25%",
        "sell_50_opt": "ขายครึ่งหนึ่ง (50%)",
        "sell_100_opt": "ขายทั้งหมด (100%)",
        "sell_usd_lbl": "จำนวนเงินที่ต้องการขาย ($ USD)",
        "sell_sum_title": "สรุปคำสั่งขาย:",
        "sell_action": "ขาย",
        "sell_add_cash": "เงินสดที่จะได้รับเพิ่ม:",
        "confirm_sell": "ยืนยันคำสั่งขาย",
        "no_shares": "คุณยังไม่มีหุ้น {sym} ในพอร์ต",
        "pick_stock_hint": "กรุณาเลือกหรือค้นหาหุ้นที่มีข้อมูลราคาเพื่อส่งคำสั่งซื้อ-ขาย",
        "err_no_cash": "ยอดเงินสดไม่เพียงพอ",
        "err_no_sh": "จำนวนหุ้นไม่เพียงพอสำหรับการขาย",
        "trade_ok": "ทำรายการ {action} หุ้น {sym} สำเร็จ!",
        "assets_title": "ภาพรวมสินทรัพย์ทั้งหมด",
        "m_net_worth": "มูลค่าพอร์ตรวม (Net Worth)",
        "m_cash": "เงินสดคงเหลือ (Cash)",
        "m_stocks": "มูลค่าหุ้นที่ถือครอง (Stocks)",
        "port_list": "รายการหุ้นในพอร์ต",
        "alloc_title": "สัดส่วนสินทรัพย์",
        "asset_col": "สินทรัพย์",
        "val_col": "มูลค่า",
        "cash_asset": "เงินสด (USD)",
        "no_port": "ตอนนี้คุณถือครองเฉพาะเงินสด ยังไม่มีหุ้นในพอร์ต",
        "tx_title": "ประวัติคำสั่งซื้อ-ขายทั้งหมด",
        "no_tx": "ยังไม่มีประวัติรายการซื้อขาย",
        "tx_cols": ["วัน-เวลา", "ประเภท", "หุ้น", "ราคา ($)", "จำนวนหุ้น", "ยอดรวม ($)"],
        "port_cols": ["หุ้น", "จำนวนหุ้น", "ต้นทุนเฉลี่ย ($)", "ราคาปัจจุบัน ($)", "มูลค่ารวม ($)", "กำไร/ขาดทุน ($)", "กำไร/ขาดทุน (%)"],
        "bt_title": "ทดสอบจัดสรรพอร์ตย้อนหลัง (Portfolio Backtesting)",
        "bt_desc": "จำลองว่าหากนำเงิน $3,000 มาแบ่งสัดส่วนลงทุนเท่าๆ กันในหุ้นที่เลือกย้อนหลัง ผลตอบแทนจะเป็นอย่างไรเมื่อเทียบกับตลาด (SPY)",
        "bt_pick": "เลือกหุ้นที่ต้องการจัดพอร์ตจำลอง (เลือกได้ 1-6 ตัว)",
        "bt_period": "ระยะเวลาย้อนหลัง",
        "bt_m_port": "มูลค่าพอร์ตจำลองของคุณ",
        "bt_m_spy": "มูลค่าหากลงทุน S&P 500 (SPY)",
        "bt_m_alpha": "ชนะ/แพ้ตลาด (Alpha)",
        "bt_curve_port": "พอร์ตจำลองของคุณ",
        "bt_curve_spy": "เกณฑ์มาตรฐาน SPY",
        "bt_y_axis": "มูลค่าพอร์ต ($ USD)",
        "bt_err": "ไม่สามารถดึงข้อมูลย้อนหลังได้ในขณะนี้:",
        "bt_empty": "กรุณาเลือกหุ้นอย่างน้อย 1 ตัวเพื่อเริ่มทดสอบ Backtest",
        "rank_title": "กระดานจัดอันดับนักลงทุน (Leaderboard)",
        "rank_desc": "จัดอันดับจากผลตอบแทนรวม (%) เทียบกับเงินตั้งต้น $3,000 ของผู้ใช้งานทั้งหมดในระบบ",
        "rank_col": "อันดับ",
        "investor_col": "นักลงทุน",
        "nw_col": "มูลค่าพอร์ตรวม ($)",
        "pnl_usd_col": "กำไร/ขาดทุน ($)",
        "ret_pct_col": "ผลตอบแทน (%)",
        "me_title": "ข้อมูลบัญชีและเหรียญตราความสำเร็จ",
        "ach_title": "🎖️ ความสำเร็จของฉัน (Achievements)",
        "unlocked": "✅ ปลดล็อกแล้ว",
        "locked": "🔒 ยังไม่ปลดล็อก",
        "b1_t": "🚀 ก้าวแรกสู่ตลาด", "b1_d": "ทำรายการซื้อขายครั้งแรก",
        "b2_t": "🧺 กระจายความเสี่ยง", "b2_d": "ถือหุ้นพร้อมกันอย่างน้อย 3 ตัว",
        "b3_t": "📈 พอร์ตเขียวสดใส", "b3_d": "ทำกำไรรวมมากกว่า +5%",
        "b4_t": "💎 เทรดเดอร์สายลุย", "b4_d": "ทำรายการซื้อขายครบ 10 ครั้ง",
        "user_locked": "Username (ไม่สามารถแก้ไขได้)",
        "disp_lbl": "ชื่อที่แสดง (Display Name)",
        "email_lbl": "อีเมล",
        "created_lbl": "วันที่สร้างบัญชี:",
        "save_prof": "บันทึกการแก้ไขโปรไฟล์",
        "prof_saved": "อัปเดตข้อมูลโปรไฟล์เรียบร้อยแล้ว!",
        "acct_mgmt": "การจัดการบัญชี",
        "reset_btn": "🔄 รีเซ็ตพอร์ตกลับเป็น $3,000",
        "reset_ok": "รีเซ็ตเงินสดเป็น $3,000.00 และล้างประวัติเรียบร้อย",
        "logout_btn": "🚪 ออกจากระบบ (Logout)",
    },
    "en": {
        "app_heading": "💸 Stock Simulator",
        "login_subtitle": "US stock market simulator — start with $3,000 virtual cash upon registration",
        "auth_login_tab": "Sign In",
        "auth_register_tab": "Create Account",
        "username": "Username",
        "password": "Password",
        "login_btn": "Sign In",
        "login_err": "Invalid username or password",
        "reg_user": "Choose a Username (letters/numbers)",
        "reg_name": "Display Name",
        "reg_email": "Email (optional)",
        "reg_pass": "Password",
        "reg_pass2": "Confirm Password",
        "reg_btn": "Create Account & Get $3,000",
        "reg_missing": "Please enter a username and password",
        "reg_mismatch": "Passwords do not match",
        "reg_success": "Account created! You received $3,000.00. You can sign in now.",
        "reg_exists": "Username is already taken. Please choose another one.",
        "db_err": "Failed to connect to Neon database",
        "db_hint": "Check Secrets for a valid DATABASE_URL and ensure psycopg2-binary is installed.",
        "greeting": "Hi",
        "net_worth": "Net Worth",
        "cash_avail": "Cash Available",
        "tab_explore": "Explore & Trade",
        "tab_assets": "My Assets",
        "tab_history": "Order History",
        "tab_backtest": "Backtest",
        "tab_rank": "Leaderboard",
        "tab_me": "Profile",
        "watchlist": " My Watchlist",
        "view_chart": "Chart",
        "cat_label": "Featured Collections",
        "cat_select": "Select Stock Collection",
        "select_sym": "Select",
        "search_label": "Search US stock ticker (e.g., AAPL, NVDA, META, KO, SPY)",
        "period_label": "Chart Period",
        "remove_fav": "Remove Watchlist",
        "add_fav": "Add Watchlist",
        "last_price": "Last Price (USD)",
        "not_found": "No market data found for '{sym}'. Try another ticker.",
        "trade_box": "Buy / Sell",
        "held_label": "Held",
        "shares_unit": "shares",
        "order_side": "Order Side",
        "buy_opt": "Buy",
        "sell_opt": "Sell",
        "buy_usd_lbl": "Order Amount ($ USD)",
        "buy_sum_title": "Buy Summary:",
        "buy_est_sh": "Est. shares:",
        "buy_rem_cash": "Cash after order:",
        "confirm_buy": "Confirm Buy",
        "no_cash": "Available cash is under $1.00",
        "sell_type_lbl": "Sell Option",
        "sell_amt_opt": "Custom Amount ($)",
        "sell_25_opt": "Sell 25%",
        "sell_50_opt": "Sell 50%",
        "sell_100_opt": "Sell 100%",
        "sell_usd_lbl": "Sell Amount ($ USD)",
        "sell_sum_title": "Sell Summary:",
        "sell_action": "Sell",
        "sell_add_cash": "Estimated cash proceeds:",
        "confirm_sell": "Confirm Sell",
        "no_shares": "You do not hold {sym} in your portfolio",
        "pick_stock_hint": "Select or search a valid ticker to place an order",
        "err_no_cash": "Insufficient cash balance",
        "err_no_sh": "Insufficient shares to sell",
        "trade_ok": "{action} order for {sym} executed!",
        "assets_title": "Portfolio Overview",
        "m_net_worth": "Net Worth",
        "m_cash": "Cash Balance",
        "m_stocks": "Stock Value",
        "port_list": "Holdings",
        "alloc_title": "Asset Allocation",
        "asset_col": "Asset",
        "val_col": "Value",
        "cash_asset": "Cash (USD)",
        "no_port": "You currently hold cash only with no open stock positions.",
        "tx_title": "Transaction History",
        "no_tx": "No transactions yet.",
        "tx_cols": ["Timestamp", "Side", "Ticker", "Price ($)", "Shares", "Total ($)"],
        "port_cols": ["Ticker", "Shares", "Avg Cost ($)", "Price ($)", "Market Value ($)", "P&L ($)", "P&L (%)"],
        "bt_title": "Portfolio Backtesting",
        "bt_desc": "Simulate equal-weighted allocation of $3,000 across selected tickers versus the benchmark (SPY).",
        "bt_pick": "Select tickers for backtest (1-6)",
        "bt_period": "Lookback Period",
        "bt_m_port": "Simulated Portfolio",
        "bt_m_spy": "S&P 500 Benchmark (SPY)",
        "bt_m_alpha": "vs. Benchmark (Alpha)",
        "bt_curve_port": "Your Portfolio",
        "bt_curve_spy": "SPY Benchmark",
        "bt_y_axis": "Portfolio Value ($ USD)",
        "bt_err": "Unable to load historical data:",
        "bt_empty": "Select at least 1 ticker to run backtest.",
        "rank_title": "Leaderboard",
        "rank_desc": "Ranked by total return (%) from the initial $3,000 balance across all users.",
        "rank_col": "Rank",
        "investor_col": "Investor",
        "nw_col": "Net Worth ($)",
        "pnl_usd_col": "P&L ($)",
        "ret_pct_col": "Return (%)",
        "me_title": "Account & Achievements",
        "ach_title": "🎖️ Achievements",
        "unlocked": "✅ Unlocked",
        "locked": "🔒 Locked",
        "b1_t": "🚀 First Trade", "b1_d": "Execute your first order",
        "b2_t": "🧺 Diversified", "b2_d": "Hold at least 3 stocks at once",
        "b3_t": "📈 Green Portfolio", "b3_d": "Achieve +5% or higher total return",
        "b4_t": "💎 Active Trader", "b4_d": "Complete at least 10 trades",
        "user_locked": "Username (read-only)",
        "disp_lbl": "Display Name",
        "email_lbl": "Email",
        "created_lbl": "Member Since:",
        "save_prof": "Save Profile",
        "prof_saved": "Profile updated!",
        "acct_mgmt": "Account Management",
        "reset_btn": "🔄 Reset Portfolio to $3,000",
        "reset_ok": "Cash reset to $3,000.00 and history cleared.",
        "logout_btn": "🚪 Sign Out",
    },
}

def t(key: str):
    lang = st.session_state.get("lang", "th")
    return LANG.get(lang, LANG["th"]).get(key, key)

def render_lang_switcher(key_suffix: str):
    choice = st.segmented_control(
        "Language / ภาษา",
        options=["th", "en"],
        format_func=lambda x: "🇹🇭 ไทย" if x == "th" else "🇺🇸 EN",
        default=st.session_state.lang,
        key=f"lang_sel_{key_suffix}"
    )
    if choice and choice != st.session_state.lang:
        st.session_state.lang = choice
        st.rerun()


LANG["th"].update({
    "brand": "Stock Simulator",
    "tab_rank": "จัดอันดับ",
    "acct_info": "ข้อมูลบัญชี",
    "your_pnl": "กำไร/ขาดทุน",
    "tab_me": "โปรไฟล์",
    "hero_badge": "จำลองการลงทุนหุ้นสหรัฐฯ ด้วยเงินเสมือน",
    "hero_title": "จัดสรรพอร์ตอย่างมีหลักการ<br>แล้วทดลองด้วยเงินเสมือน",
    "hero_sub": "สมัครแล้วรับเงินทดลอง <b>$3,000</b> ทันที คำนวณสัดส่วนการลงทุนด้วย Mean-Variance ทดสอบกับข้อมูลที่โมเดลไม่เคยเห็น แล้วซื้อขายด้วยราคาตลาดจริง",
    "hero_f1": "จัดสรรพอร์ต + Train/Test",
    "hero_f2": "กราฟแท่งเทียนแบบมืออาชีพ",
    "hero_f3": "กระดานจัดอันดับนักลงทุน",
    "login_welcome": "ยินดีต้อนรับกลับมา",
    "login_hint": "เข้าสู่ระบบเพื่อดูพอร์ตและส่งคำสั่งซื้อขาย",
    "footer_note": "ข้อมูลราคาจาก Yahoo Finance · เพื่อการศึกษาเท่านั้น ไม่ใช่คำแนะนำการลงทุน",
    "tab_optimize": "จัดสรรพอร์ต",
    "tab_portfolio": "พอร์ตของฉัน",
    "market_us": "ตลาดสหรัฐฯ",
    "pf_sub": "ภาพรวมสินทรัพย์ หุ้นที่ถือ และประวัติคำสั่งซื้อขายทั้งหมดในหน้าเดียว",
    "pct_of_port": "{p:.1f}% ของพอร์ต",
    "from_start": "จากเงินตั้งต้น $3,000",
    "filter_all": "ทั้งหมด",
    "opt_title": "จัดสรรพอร์ตการลงทุน",
    "opt_sub": "หาสัดส่วนการลงทุนที่เหมาะสมจากข้อมูลช่วงฝึกสอน (Train) แล้ววัดผลจริงในช่วงทดสอบ (Test) ที่โมเดลไม่เคยเห็น",
    "opt_steps": ["เลือกสินทรัพย์", "แบ่ง Train / Test", "คำนวณสัดส่วน", "ทดสอบย้อนหลัง"],
    "opt_assets": "1 · สินทรัพย์ในพอร์ต (เลือก 2–10 ตัว)",
    "opt_split": "2 · ช่วงข้อมูลและการแบ่ง Train / Test",
    "opt_method": "3 · วิธีคำนวณสัดส่วน",
    "opt_period": "ข้อมูลย้อนหลัง",
    "opt_train_pct": "สัดส่วนข้อมูล Train (%)",
    "opt_rf": "อัตราผลตอบแทนไร้ความเสี่ยง (% ต่อปี)",
    "opt_maxw": "น้ำหนักสูงสุดต่อตัว (%)",
    "opt_equal": "แบ่งเท่ากัน",
    "opt_need2": "กรุณาเลือกสินทรัพย์อย่างน้อย 2 ตัว",
    "opt_err": "คำนวณไม่สำเร็จ:",
    "opt_short": "ข้อมูลน้อยเกินไปสำหรับการแบ่ง Train/Test ลองเพิ่มช่วงข้อมูลย้อนหลัง",
    "opt_split_note": "ผลตอบแทนเฉลี่ยและเมทริกซ์ความแปรปรวนร่วมคำนวณจากช่วง Train เท่านั้น",
    "opt_days": "{n:,} วัน",
    "opt_k_ret": "ผลตอบแทนคาดหวัง (Train)",
    "opt_k_vol": "ความผันผวน (Train)",
    "opt_k_sharpe": "Sharpe (Train → Test)",
    "opt_k_test": "ผลตอบแทนจริง (Test)",
    "opt_per_year": "ต่อปี",
    "opt_spy_same": "SPY ช่วงเดียวกัน {v:+.2f}%",
    "opt_frontier": "Efficient Frontier (ช่วง Train)",
    "opt_random": "พอร์ตสุ่ม",
    "opt_single": "หุ้นรายตัว",
    "opt_x": "ความเสี่ยง (ความผันผวนต่อปี)",
    "opt_y": "ผลตอบแทนคาดหวังต่อปี",
    "opt_weights": "สัดส่วนที่ได้",
    "opt_asset_col": "สินทรัพย์",
    "opt_oos": "ผลในช่วงทดสอบ (Out-of-sample) · เริ่ม $3,000",
    "opt_method_col": "วิธี",
    "opt_m_final": "มูลค่าสุดท้าย ($)",
    "opt_m_total": "ผลตอบแทนรวม (%)",
    "opt_m_ann": "ต่อปี (%)",
    "opt_m_vol": "ความผันผวน (%)",
    "opt_m_sharpe": "Sharpe",
    "opt_m_mdd": "Max Drawdown (%)",
    "opt_apply": "นำสัดส่วน {m} ไปซื้อในพอร์ตจำลอง",
    "opt_apply_desc": "แบ่งเงินสด ${cash:,.2f} ตามสัดส่วนด้านล่าง แล้วส่งคำสั่งซื้อที่ราคาตลาดล่าสุด (ข้ามรายการที่ต่ำกว่า $1)",
    "opt_apply_cols": ["หุ้น", "สัดส่วน (%)", "ราคาล่าสุด ($)", "จำนวนเงิน ($)", "จำนวนหุ้นโดยประมาณ"],
    "opt_apply_confirm": "ฉันตรวจสอบรายการแล้ว",
    "opt_apply_btn": "ส่งคำสั่งซื้อทั้งหมด",
    "opt_apply_ok": "ส่งคำสั่งซื้อสำเร็จ {n} รายการ",
    "opt_apply_none": "เงินสดไม่พอสำหรับการซื้อตามสัดส่วนนี้",
    "opt_footnote": "แบบจำลอง Mean-Variance (Markowitz) แก้ด้วย SciPy (SLSQP) · ไม่ขายชอร์ต · ผลในอดีตไม่ได้รับประกันผลในอนาคต",
    "bt_stats": "สถิติเปรียบเทียบ",
    "bt_metric": "ตัวชี้วัด",
    "bt_port": "พอร์ตจำลอง",
    "rank_you": "อันดับของคุณ",
    "rank_of": "จาก {n}",
    "you_tag": "(คุณ)",
    "member_since": "สมาชิกตั้งแต่",
    "progress": "ความคืบหน้า",
    "reset_desc": "ล้างหุ้นและประวัติทั้งหมด แล้วเริ่มใหม่ด้วยเงินสด $3,000 ย้อนกลับไม่ได้",
    "reset_confirm": "ยืนยันว่าต้องการรีเซ็ตพอร์ต",
    "ohlc_vol": "Vol",
    "w52h": "สูงสุด 52 สัปดาห์",
    "w52l": "ต่ำสุด 52 สัปดาห์",
    "vol_lbl": "ปริมาณซื้อขาย",
})

LANG["en"].update({
    "brand": "Stock Simulator",
    "acct_info": "Account details",
    "hero_badge": "US stock simulator with virtual cash",
    "hero_title": "Allocate with discipline,<br>then practice with virtual cash",
    "hero_sub": "Get <b>$3,000</b> virtual cash on sign-up. Compute allocations with Mean-Variance, test them on data the model has never seen, then trade at real market prices.",
    "hero_f1": "Allocation + Train/Test",
    "hero_f2": "Pro candlestick charts",
    "hero_f3": "Investor leaderboard",
    "login_welcome": "Welcome back",
    "login_hint": "Sign in to see your portfolio and place orders",
    "footer_note": "Prices from Yahoo Finance · For education only, not investment advice",
    "tab_optimize": "Allocation",
    "tab_portfolio": "My Portfolio",
    "market_us": "US Market",
    "pf_sub": "Assets, holdings and the full order history in one place",
    "pct_of_port": "{p:.1f}% of portfolio",
    "from_start": "from $3,000 start",
    "filter_all": "All",
    "opt_title": "Portfolio Allocation",
    "opt_sub": "Find allocation weights on the training period, then measure them on a test period the model has never seen",
    "opt_steps": ["Pick assets", "Train / Test split", "Compute weights", "Backtest"],
    "opt_assets": "1 · Assets (pick 2–10)",
    "opt_split": "2 · Data range and Train / Test split",
    "opt_method": "3 · Allocation method",
    "opt_period": "Lookback",
    "opt_train_pct": "Train share (%)",
    "opt_rf": "Risk-free rate (% p.a.)",
    "opt_maxw": "Max weight per asset (%)",
    "opt_equal": "Equal weight",
    "opt_need2": "Select at least 2 assets",
    "opt_err": "Optimization failed:",
    "opt_short": "Not enough data for a Train/Test split. Try a longer lookback.",
    "opt_split_note": "Mean returns and the covariance matrix use the Train period only",
    "opt_days": "{n:,} days",
    "opt_k_ret": "Expected return (Train)",
    "opt_k_vol": "Volatility (Train)",
    "opt_k_sharpe": "Sharpe (Train → Test)",
    "opt_k_test": "Actual return (Test)",
    "opt_per_year": "per year",
    "opt_spy_same": "SPY same period {v:+.2f}%",
    "opt_frontier": "Efficient Frontier (Train)",
    "opt_random": "Random portfolios",
    "opt_single": "Single assets",
    "opt_x": "Risk (annual volatility)",
    "opt_y": "Expected annual return",
    "opt_weights": "Resulting weights",
    "opt_asset_col": "Asset",
    "opt_oos": "Out-of-sample results · starting at $3,000",
    "opt_method_col": "Method",
    "opt_m_final": "Final value ($)",
    "opt_m_total": "Total return (%)",
    "opt_m_ann": "Annualized (%)",
    "opt_m_vol": "Volatility (%)",
    "opt_m_sharpe": "Sharpe",
    "opt_m_mdd": "Max drawdown (%)",
    "opt_apply": "Buy the {m} weights in my simulator",
    "opt_apply_desc": "Splits your ${cash:,.2f} cash by the weights below and buys at the latest price (orders under $1 are skipped)",
    "opt_apply_cols": ["Ticker", "Weight (%)", "Last price ($)", "Amount ($)", "Est. shares"],
    "opt_apply_confirm": "I have reviewed these orders",
    "opt_apply_btn": "Place all buy orders",
    "opt_apply_ok": "{n} buy orders placed",
    "opt_apply_none": "Not enough cash to buy these weights",
    "opt_footnote": "Mean-Variance (Markowitz) model solved with SciPy (SLSQP) · long only · past results do not guarantee future returns",
    "bt_stats": "Comparison",
    "bt_metric": "Metric",
    "bt_port": "Portfolio",
    "rank_you": "Your rank",
    "rank_of": "of {n}",
    "you_tag": "(you)",
    "member_since": "Member since",
    "progress": "Progress",
    "reset_desc": "Clears all holdings and history and restarts with $3,000 cash. This cannot be undone.",
    "reset_confirm": "I want to reset my portfolio",
    "ohlc_vol": "Vol",
    "your_pnl": "Your P&L",
    "w52h": "52W High",
    "w52l": "52W Low",
    "vol_lbl": "Volume",
})

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&family=IBM+Plex+Sans+Thai:wght@400;500;600;700&display=swap');

    :root {
        --bg: #0B0D12;
        --bg-2: #0F1117;
        --surface: #131722;
        --hover: #1C2030;
        --line: #2A2E39;
        --text: #D1D4DC;
        --text-strong: #F2F3F5;
        --muted: #8C93A3;
        --accent: #2962FF;
        --up: #089981;
        --down: #F23645;
    }
    html, body, .stApp, [class*="css"], button, input, textarea, select {
        font-family: 'Figtree', 'IBM Plex Sans Thai', system-ui, sans-serif;
    }
    .stApp { background: var(--bg); color: var(--text); }
    header[data-testid="stHeader"] { background: transparent; }
    .block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 1440px; }
    h1, h2, h3, h4 { color: var(--text-strong); font-weight: 700; letter-spacing: -0.02em; }
    .num { font-variant-numeric: tabular-nums; }
    .up { color: var(--up); }
    .down { color: var(--down); }
    .muted { color: var(--muted); }

    /* ---------- top bar ---------- */
    .brand { display: flex; align-items: center; gap: 10px; height: 44px; }
    .brand-logo { width: 26px; height: 26px; border-radius: 7px; background: var(--accent); display: flex; align-items: center; justify-content: center; }
    .brand-name { font-weight: 800; font-size: 17px; color: var(--text-strong); letter-spacing: -0.02em; }
    .acct { display: flex; justify-content: flex-end; gap: 20px; align-items: center; }
    .acct-item { display: flex; flex-direction: column; align-items: flex-end; line-height: 1.25; }
    .acct-label { font-size: 12px; color: var(--muted); }
    .acct-value { font-size: 15px; font-weight: 700; color: var(--text-strong); font-variant-numeric: tabular-nums; }
    .tape {
        display: flex; gap: 32px; overflow-x: auto; align-items: center;
        padding: 8px 14px; margin: 6px 0 4px;
        background: var(--bg-2); border: 1px solid var(--line); border-radius: 8px;
        font-size: 13px; white-space: nowrap; font-variant-numeric: tabular-nums;
    }
    .tape-k { font-size: 11px; font-weight: 700; letter-spacing: .08em; color: var(--muted); text-transform: uppercase; }
    .tape-item { display: flex; gap: 8px; align-items: baseline; }
    .tape-sym { color: var(--text); font-weight: 700; }
    .tape-name { color: var(--muted); font-size: 12px; }

    /* ---------- tabs = main nav ---------- */
    div[data-baseweb="tab-list"] { gap: 2px; border-bottom: 1px solid var(--line); overflow-x: auto; }
    button[data-baseweb="tab"] { height: 46px; padding: 0 14px; background: transparent; white-space: nowrap; }
    button[data-baseweb="tab"] p { color: var(--muted); font-weight: 600; font-size: 14px; }
    button[data-baseweb="tab"][aria-selected="true"] p { color: var(--text-strong); font-weight: 700; }
    button[data-baseweb="tab"]:hover p { color: var(--text-strong); }
    div[data-baseweb="tab-highlight"] { background-color: var(--accent) !important; height: 2px; }
    div[data-baseweb="tab-border"] { display: none; }

    /* ---------- page headings ---------- */
    .page-h { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 12px; margin: 8px 0 6px; }
    .page-h h1 { margin: 0; padding: 0; font-size: 26px; font-weight: 800; }
    .page-h p { margin: 4px 0 0; color: var(--muted); font-size: 14px; }
    .steps { display: flex; flex-wrap: wrap; gap: 8px 18px; list-style: none; margin: 0; padding: 0; font-size: 13px; }
    .steps li { display: flex; align-items: center; gap: 8px; color: var(--text); font-weight: 600; font-size: 13px; }
    .steps b { display: inline-flex; width: 22px; height: 22px; border-radius: 50%; background: var(--accent); color: #fff; align-items: center; justify-content: center; font-size: 12px; }
    .sec-title { font-size: 15px; font-weight: 700; color: var(--text-strong); margin: 2px 0 8px; }
    .label { font-size: 12px; font-weight: 600; color: #B2B5BE; margin-bottom: 4px; }

    /* ---------- cards / metrics ---------- */
    div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlock"]:has(> div > div[data-testid="stVerticalBlockBorderWrapper"]) {
        border-radius: 10px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] { background: var(--surface); border-color: var(--line) !important; }
    div[data-testid="stMetric"] {
        background: var(--surface); border: 1px solid var(--line);
        border-radius: 10px; padding: 14px 16px;
    }
    div[data-testid="stMetricLabel"] p { color: var(--muted); font-size: 13px; }
    div[data-testid="stMetricValue"] { font-size: 24px; font-weight: 700; color: var(--text-strong); font-variant-numeric: tabular-nums; }
    div[data-testid="stMetricDelta"] { font-variant-numeric: tabular-nums; }
    div[data-testid="stPlotlyChart"] { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 6px; }
    div[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
    hr { border-color: var(--line); }

    /* ---------- buttons ---------- */
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        border-radius: 8px; border: 1px solid var(--line);
        background: transparent; color: var(--text); font-weight: 600; min-height: 40px;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover { background: var(--hover); border-color: #3A3F4C; color: var(--text-strong); }
    .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"],
    button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
        background: var(--accent); border: none; color: #fff; font-weight: 700; min-height: 44px;
    }
    .stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover { background: #1E53E5; color: #fff; }

    /* ---------- inputs ---------- */
    div[data-baseweb="input"] > div, div[data-baseweb="select"] > div, div[data-baseweb="base-input"], div[data-baseweb="textarea"] {
        background: var(--bg) !important; border-radius: 8px !important; border-color: var(--line) !important;
    }
    div[data-baseweb="input"]:focus-within > div, div[data-baseweb="select"]:focus-within > div { border-color: var(--accent) !important; }
    span[data-baseweb="tag"] { background: rgba(41,98,255,.18) !important; border: 1px solid var(--accent); border-radius: 6px !important; }
    span[data-baseweb="tag"] span { color: var(--text-strong); font-weight: 700; }
    label[data-testid="stWidgetLabel"] p { color: #B2B5BE; font-size: 12px; font-weight: 600; }

    /* ---------- watchlist ---------- */
    .wl-row { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 8px; align-items: center; padding: 6px 4px; }
    .wl-sym { font-weight: 700; color: var(--text-strong); font-size: 14px; }
    .wl-right { display: flex; flex-direction: column; align-items: flex-end; font-variant-numeric: tabular-nums; }
    .wl-px { color: var(--text-strong); font-size: 14px; }
    .wl-ch { font-size: 12px; font-weight: 600; }
    .panel-title { font-size: 13px; color: var(--text-strong); margin: 2px 0 8px; font-weight: 700; }

    .quote-head .q-sym { font-weight: 800; font-size: 24px; margin-right: 10px; color: var(--text-strong); }
    .quote-head .q-name { color: var(--muted); font-size: 14px; }
    .quote-head .q-price { font-weight: 700; font-size: 34px; margin-right: 8px; color: var(--text-strong); font-variant-numeric: tabular-nums; }
    .quote-head .q-ch { font-size: 16px; font-weight: 700; }
    .ohlc { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; margin-top: 4px; }
    .ohlc b { font-weight: 600; }

    /* ---------- split bar (Train / Test) ---------- */
    .split { display: flex; height: 44px; border-radius: 8px; overflow: hidden; border: 1px solid var(--line); font-size: 13px; font-variant-numeric: tabular-nums; margin: 4px 0 6px; }
    .split > div { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 0 14px; min-width: 0; white-space: nowrap; overflow: hidden; }
    .split .tr { background: rgba(41,98,255,.18); }
    .split .te { background: rgba(247,166,0,.14); border-left: 3px solid var(--text-strong); }
    .split b { color: var(--text-strong); }
    .split span { color: #B2B5BE; overflow: hidden; text-overflow: ellipsis; }

    /* ---------- login ---------- */
    .hero { padding: 40px 0 8px; }
    .hero-badge { display: inline-flex; align-items: center; gap: 8px; border: 1px solid var(--line); background: var(--surface); border-radius: 999px; padding: 6px 12px; font-size: 13px; color: #B2B5BE; }
    .hero-badge i { width: 7px; height: 7px; border-radius: 50%; background: var(--up); display: inline-block; }
    .hero-title { font-weight: 800; font-size: clamp(34px, 4.2vw, 54px); line-height: 1.15; letter-spacing: -0.03em; color: var(--text-strong); margin: 22px 0 16px; }
    .hero-sub { color: #A3A9B7; font-size: 17px; line-height: 1.65; max-width: 540px; }
    .hero-sub b { color: var(--text-strong); }
    .hero-feats { display: flex; flex-wrap: wrap; gap: 10px 26px; margin-top: 26px; font-size: 15px; color: #B2B5BE; list-style: none; padding: 0; }
    .hero-feats li { display: flex; align-items: center; gap: 8px; }
    .hero-feats i { width: 8px; height: 8px; border-radius: 2px; background: var(--accent); display: inline-block; }
    .auth-h { font-size: 22px; font-weight: 700; color: var(--text-strong); margin: 6px 0 2px; }
    .auth-p { font-size: 14px; color: var(--muted); margin: 0 0 6px; }
    .footer-note { text-align: center; color: var(--muted); font-size: 13px; padding: 28px 0 0; border-top: 1px solid #1E222D; margin-top: 40px; }

    /* ---------- leaderboard / profile ---------- */
    .podium { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin: 6px 0 14px; }
    .pod { flex: 1 1 200px; background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 18px; display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; }
    .pod.first { border-color: #F7B500; padding-top: 26px; }
    .pod .rk { width: 28px; height: 28px; border-radius: 50%; color: #0B0D12; font-weight: 800; display: flex; align-items: center; justify-content: center; font-size: 13px; }
    .pod .av { width: 52px; height: 52px; border-radius: 50%; background: var(--hover); color: var(--text-strong); font-weight: 800; font-size: 20px; display: flex; align-items: center; justify-content: center; }
    .pod .nm { font-weight: 700; color: var(--text-strong); }
    .pod .un { font-size: 12px; color: var(--muted); }
    .pod .rt { font-size: 22px; font-weight: 800; font-variant-numeric: tabular-nums; }
    .pod .nw { font-size: 13px; color: #B2B5BE; font-variant-numeric: tabular-nums; }
    .me-card { display: flex; flex-wrap: wrap; align-items: center; gap: 18px; background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 18px 20px; margin-bottom: 14px; }
    .me-av { width: 64px; height: 64px; border-radius: 50%; background: var(--accent); color: #fff; font-weight: 800; font-size: 26px; display: flex; align-items: center; justify-content: center; }
    .me-name { font-size: 22px; font-weight: 800; color: var(--text-strong); }
    .me-sub { font-size: 14px; color: var(--muted); }
    .me-stats { margin-left: auto; display: flex; gap: 28px; font-variant-numeric: tabular-nums; }
    .me-stats div { display: flex; flex-direction: column; }
    .me-stats span { font-size: 12px; color: var(--muted); }
    .me-stats b { font-size: 20px; color: var(--text-strong); }
    .badge { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 6px; height: 100%; box-sizing: border-box; }
    .badge.locked { background: var(--bg-2); }
    .badge .b-t { font-size: 15px; font-weight: 700; color: var(--text-strong); }
    .badge.locked .b-t { color: #B2B5BE; }
    .badge .b-d { font-size: 13px; color: var(--muted); line-height: 1.5; }
    .badge .b-ok { font-size: 12px; font-weight: 700; color: #22C3A6; }
    .bar { height: 6px; border-radius: 3px; background: var(--line); overflow: hidden; }
    .bar > i { display: block; height: 100%; background: var(--accent); }
    .bar-lbl { display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }

    @media (max-width: 640px) {
        .block-container { padding-left: 1rem; padding-right: 1rem; }
        .acct { justify-content: flex-start; }
        .me-stats { margin-left: 0; }
    }
    @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
""", unsafe_allow_html=True)

PLOT_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Figtree, IBM Plex Sans Thai, sans-serif", color="#8C93A3", size=12),
)
GRID = "#2A2E39"
C_UP, C_DN, C_ACC = "#089981", "#F23645", "#2962FF"
METHOD_COLORS = {"Max Sharpe": "#2962FF", "Min Variance": "#00BCD4", "EQUAL": "#F7A600"}
ALLOC_COLORS = ["#2962FF", "#00BCD4", "#F7A600", "#AB47BC", "#26A69A", "#EC407A", "#7E57C2", "#FFCA28", "#5D606B"]

INITIAL_CASH = 3000.0

STOCK_COLLECTIONS = {
    "Popular": ["AAPL", "NVDA", "TSLA", "MSFT", "GOOGL", "AMZN"],
    "AI & Semis": ["NVDA", "AMD", "AVGO", "TSM", "MSFT", "PLTR"],
    "Consumer": ["AAPL", "KO", "MCD", "SBUX", "NKE", "DIS"],
    "ETFs": ["SPY", "QQQ", "VOO", "VTI", "SCHD", "SOXX"]
}

# ==================== 1. ระบบฐานข้อมูล Neon (PostgreSQL) ====================
def get_conn():
    return psycopg2.connect(st.secrets["DATABASE_URL"])

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            email TEXT,
            cash DOUBLE PRECISION DEFAULT 3000.0,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS portfolios (
            username TEXT,
            symbol TEXT,
            shares DOUBLE PRECISION,
            avg_cost DOUBLE PRECISION,
            PRIMARY KEY (username, symbol)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id SERIAL PRIMARY KEY,
            username TEXT,
            timestamp TEXT,
            action TEXT,
            symbol TEXT,
            price DOUBLE PRECISION,
            shares DOUBLE PRECISION,
            total_usd DOUBLE PRECISION
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS watchlists (
            username TEXT,
            symbol TEXT,
            PRIMARY KEY (username, symbol)
        )
    """)
    conn.commit()
    c.close()
    conn.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username: str, password: str, display_name: str, email: str):
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, password_hash, display_name, email, cash, created_at) VALUES (%s, %s, %s, %s, %s, %s)",
            (username, hash_password(password), display_name, email, INITIAL_CASH, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        for default_sym in ["AAPL", "NVDA", "SPY"]:
            c.execute("INSERT INTO watchlists (username, symbol) VALUES (%s, %s) ON CONFLICT DO NOTHING", (username, default_sym))
        conn.commit()
        return True, t("reg_success")
    except psycopg2.IntegrityError:
        conn.rollback()
        return False, t("reg_exists")
    finally:
        c.close()
        conn.close()

def authenticate_user(username: str, password: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT password_hash FROM users WHERE username = %s", (username,))
    row = c.fetchone()
    c.close()
    conn.close()
    return bool(row and row[0] == hash_password(password))

def get_user_profile(username: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT username, display_name, email, cash, created_at FROM users WHERE username = %s", (username,))
    row = c.fetchone()
    c.close()
    conn.close()
    if row:
        return {"username": row[0], "display_name": row[1], "email": row[2], "cash": row[3], "created_at": row[4]}
    return None

def update_profile(username: str, display_name: str, email: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE users SET display_name = %s, email = %s WHERE username = %s", (display_name, email, username))
    conn.commit()
    c.close()
    conn.close()

def reset_account(username: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE users SET cash = %s WHERE username = %s", (INITIAL_CASH, username))
    c.execute("DELETE FROM portfolios WHERE username = %s", (username,))
    c.execute("DELETE FROM transactions WHERE username = %s", (username,))
    conn.commit()
    c.close()
    conn.close()

def get_portfolio(username: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT symbol, shares, avg_cost FROM portfolios WHERE username = %s AND shares > 0", (username,))
    rows = c.fetchall()
    c.close()
    conn.close()
    return [{"symbol": r[0], "shares": r[1], "avg_cost": r[2]} for r in rows]

def get_watchlist(username: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT symbol FROM watchlists WHERE username = %s ORDER BY symbol", (username,))
    rows = c.fetchall()
    c.close()
    conn.close()
    return [r[0] for r in rows]

def toggle_watchlist(username: str, symbol: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT 1 FROM watchlists WHERE username = %s AND symbol = %s", (username, symbol))
    exists = c.fetchone()
    if exists:
        c.execute("DELETE FROM watchlists WHERE username = %s AND symbol = %s", (username, symbol))
    else:
        c.execute("INSERT INTO watchlists (username, symbol) VALUES (%s, %s)", (username, symbol))
    conn.commit()
    c.close()
    conn.close()

def get_transactions(username: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "SELECT timestamp, action, symbol, price, shares, total_usd FROM transactions WHERE username = %s ORDER BY id DESC",
        (username,)
    )
    rows = c.fetchall()
    c.close()
    conn.close()
    return pd.DataFrame(rows, columns=t("tx_cols"))

def get_all_users_holdings():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT username, display_name, cash FROM users")
    users = c.fetchall()
    c.execute("SELECT username, symbol, shares, avg_cost FROM portfolios WHERE shares > 0")
    ports = c.fetchall()
    c.close()
    conn.close()
    return users, ports

def execute_trade(username: str, action: str, symbol: str, price: float, shares: float, total_usd: float):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT cash FROM users WHERE username = %s", (username,))
    cash = c.fetchone()[0]

    c.execute("SELECT shares, avg_cost FROM portfolios WHERE username = %s AND symbol = %s", (username, symbol))
    pos = c.fetchone()

    if action == "BUY":
        if total_usd > cash + 1e-6:
            c.close()
            conn.close()
            return False, t("err_no_cash")
        new_cash = max(0.0, cash - total_usd)
        if pos:
            old_shares, old_cost = pos
            new_shares = old_shares + shares
            new_avg = ((old_shares * old_cost) + total_usd) / new_shares
            c.execute("UPDATE portfolios SET shares = %s, avg_cost = %s WHERE username = %s AND symbol = %s", (new_shares, new_avg, username, symbol))
        else:
            c.execute("INSERT INTO portfolios (username, symbol, shares, avg_cost) VALUES (%s, %s, %s, %s)", (username, symbol, shares, price))
    elif action == "SELL":
        if not pos or shares > pos[0] + 1e-6:
            c.close()
            conn.close()
            return False, t("err_no_sh")
        new_cash = cash + total_usd
        rem_shares = pos[0] - shares
        if rem_shares <= 1e-6:
            c.execute("DELETE FROM portfolios WHERE username = %s AND symbol = %s", (username, symbol))
        else:
            c.execute("UPDATE portfolios SET shares = %s WHERE username = %s AND symbol = %s", (rem_shares, username, symbol))

    c.execute("UPDATE users SET cash = %s WHERE username = %s", (new_cash, username))
    c.execute(
        "INSERT INTO transactions (username, timestamp, action, symbol, price, shares, total_usd) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (username, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), action, symbol, round(price, 2), round(shares, 6), round(total_usd, 2))
    )
    conn.commit()
    c.close()
    conn.close()
    return True, t("trade_ok").format(action=action, sym=symbol)

try:
    init_db()
except Exception as e:
    st.error(f"{t('db_err')}: {e}")
    st.info(t("db_hint"))
    st.stop()

# ==================== 2. ฟังก์ชันดึงข้อมูล Yahoo Finance ====================
@st.cache_data(ttl=60)
def fetch_stock(ticker: str, period: str = "1mo"):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        if hist.empty:
            return None, None
        cur_price = float(hist["Close"].iloc[-1])
        prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else cur_price
        change = cur_price - prev_close
        pct = (change / prev_close) * 100 if prev_close else 0.0

        fast_info = getattr(stock, "fast_info", {})
        high_52 = fast_info.get("year_high", float(hist["High"].max()))
        low_52 = fast_info.get("year_low", float(hist["Low"].min()))
        short_name = ticker.upper()
        try:
            short_name = stock.info.get("shortName", ticker.upper())
        except Exception:
            pass

        info = {
            "symbol": ticker.upper(),
            "name": short_name,
            "price": cur_price,
            "change": change,
            "pct_change": pct,
            "high_52": high_52,
            "low_52": low_52
        }
        return hist, info
    except Exception:
        return None, None

@st.cache_data(ttl=300)
def fetch_backtest_prices(tickers: list, period: str = "1y"):
    data = yf.download(tickers, period=period, progress=False)["Close"]
    if isinstance(data, pd.Series):
        data = data.to_frame(name=tickers[0])
    return data.dropna()


# ==================== 2.5 ฟังก์ชันวิเคราะห์พอร์ต (Mean-Variance + Train/Test) ====================
from scipy.optimize import minimize

OPT_UNIVERSE = ["AAPL", "NVDA", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "JPM", "KO",
                "JNJ", "PG", "XOM", "GLD", "TLT", "SPY", "QQQ"]
TRADING_DAYS = 252


def perf_stats(daily_returns: pd.Series, start: float = INITIAL_CASH, rf: float = 0.0):
    """เส้นมูลค่าพอร์ตและตัวชี้วัดจากผลตอบแทนรายวัน"""
    r = daily_returns.dropna()
    curve = start * (1 + r).cumprod()
    n = max(len(r), 1)
    total = curve.iloc[-1] / start - 1 if len(curve) else 0.0
    ann = (1 + total) ** (TRADING_DAYS / n) - 1
    vol = float(r.std() * np.sqrt(TRADING_DAYS)) if n > 1 else 0.0
    sharpe = (ann - rf) / vol if vol > 0 else 0.0
    mdd = float((curve / curve.cummax() - 1).min()) if len(curve) else 0.0
    return curve, {
        "final": float(curve.iloc[-1]) if len(curve) else start,
        "total": total * 100, "ann": ann * 100, "vol": vol * 100,
        "sharpe": sharpe, "mdd": mdd * 100,
    }


def _clean_weights(w):
    w = np.clip(np.asarray(w, dtype=float), 0, None)
    w[w < 1e-4] = 0
    return w / w.sum()


@st.cache_data(ttl=3600, show_spinner=False)
def run_optimization(tickers: tuple, period: str, train_ratio: float, rf: float, max_w: float):
    assets = list(dict.fromkeys(tickers))
    prices = fetch_backtest_prices(sorted(set(assets + ["SPY"])), period=period)
    rets = prices.pct_change().dropna()
    split = int(len(rets) * train_ratio)
    if split < 60 or len(rets) - split < 20:
        raise ValueError("short")
    train, test = rets.iloc[:split], rets.iloc[split:]

    mu = train[assets].mean().values * TRADING_DAYS
    cov = train[assets].cov().values * TRADING_DAYS
    n = len(assets)
    cap = max(max_w, 1.0 / n + 1e-6)
    bounds = [(0.0, cap)] * n
    cons = ({"type": "eq", "fun": lambda w: np.sum(w) - 1},)
    w0 = np.full(n, 1.0 / n)

    def p_ret(w): return float(w @ mu)
    def p_vol(w): return float(np.sqrt(max(w @ cov @ w, 0)))
    def solve(fun, extra=()):
        res = minimize(fun, w0, method="SLSQP", bounds=bounds, constraints=cons + tuple(extra),
                       options={"maxiter": 500, "ftol": 1e-10})
        return res

    w_ms = _clean_weights(solve(lambda w: -(p_ret(w) - rf) / max(p_vol(w), 1e-9)).x)
    w_mv = _clean_weights(solve(p_vol).x)
    w_eq = w0.copy()
    w_hi = solve(lambda w: -p_ret(w)).x

    frontier = []
    for tgt in np.linspace(p_ret(w_mv), p_ret(w_hi), 30):
        res = solve(p_vol, ({"type": "eq", "fun": lambda w, t=tgt: p_ret(w) - t},))
        if res.success:
            frontier.append((p_vol(res.x), p_ret(res.x)))

    rng = np.random.default_rng(42)
    rand_w = rng.dirichlet(np.ones(n), 600)
    rand_ret = rand_w @ mu
    rand_vol = np.sqrt(np.einsum("ij,jk,ik->i", rand_w, cov, rand_w))

    methods = {"Max Sharpe": w_ms, "Min Variance": w_mv, "EQUAL": w_eq}
    train_stats = {k: {"ret": p_ret(w) * 100, "vol": p_vol(w) * 100,
                       "sharpe": (p_ret(w) - rf) / max(p_vol(w), 1e-9)} for k, w in methods.items()}
    test_curves, test_stats = {}, {}
    for k, w in methods.items():
        test_curves[k], test_stats[k] = perf_stats(test[assets] @ w, rf=rf)
    test_curves["SPY"], test_stats["SPY"] = perf_stats(test["SPY"], rf=rf)

    return {
        "assets": assets, "mu": mu, "vols": np.sqrt(np.diag(cov)),
        "weights": methods, "train_stats": train_stats,
        "test_curves": test_curves, "test_stats": test_stats,
        "frontier": frontier, "rand": (rand_vol, rand_ret),
        "dates": (rets.index[0], train.index[-1], test.index[0], rets.index[-1]),
        "n_train": len(train), "n_test": len(test),
    }

# ==================== 3. ตัวช่วยแสดงผล ====================
LOGO_SVG = ("<svg width='16' height='16' viewBox='0 0 28 28' aria-hidden='true'>"
            "<path d='M5 19l6-7 5 4 7-9' fill='none' stroke='#fff' stroke-width='3' "
            "stroke-linecap='round' stroke-linejoin='round'/></svg>")


def cls(v: float) -> str:
    return "up" if v >= 0 else "down"


def signed_usd(v: float) -> str:
    return f"+${v:,.2f}" if v >= 0 else f"−${-v:,.2f}"


def page_header(title: str, sub: str, right_html: str = ""):
    st.markdown(f"<div class='page-h'><div><h1>{title}</h1><p>{sub}</p></div>{right_html}</div>",
                unsafe_allow_html=True)


def method_label(k: str) -> str:
    return t("opt_equal") if k == "EQUAL" else k


# ==================== 4. หน้า Login / Register ====================
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "selected_ticker" not in st.session_state:
    st.session_state.selected_ticker = "AAPL"

if st.session_state.logged_in_user is None:
    top_l, top_r = st.columns([4, 1])
    top_l.markdown(f"<div class='brand'><span class='brand-logo'>{LOGO_SVG}</span>"
                   f"<span class='brand-name'>{t('brand')}</span></div>", unsafe_allow_html=True)
    with top_r:
        render_lang_switcher("auth")

    col_hero, _, col_auth = st.columns([1.25, 0.12, 1], vertical_alignment="center")
    with col_hero:
        st.markdown(
            f"<div class='hero'><span class='hero-badge'><i></i>{t('hero_badge')}</span>"
            f"<div class='hero-title'>{t('hero_title')}</div>"
            f"<div class='hero-sub'>{t('hero_sub')}</div>"
            f"<ul class='hero-feats'><li><i></i>{t('hero_f1')}</li><li><i></i>{t('hero_f2')}</li>"
            f"<li><i></i>{t('hero_f3')}</li></ul></div>",
            unsafe_allow_html=True,
        )
    with col_auth:
        with st.container(border=True):
            auth_tab1, auth_tab2 = st.tabs([t("auth_login_tab"), t("auth_register_tab")])
            with auth_tab1:
                st.markdown(f"<div class='auth-h'>{t('login_welcome')}</div><p class='auth-p'>{t('login_hint')}</p>",
                            unsafe_allow_html=True)
                with st.form("login_form", border=False):
                    l_user = st.text_input(t("username")).strip()
                    l_pass = st.text_input(t("password"), type="password")
                    if st.form_submit_button(t("login_btn"), type="primary", width="stretch"):
                        if authenticate_user(l_user, l_pass):
                            st.session_state.logged_in_user = l_user
                            st.rerun()
                        else:
                            st.error(t("login_err"))
            with auth_tab2:
                with st.form("register_form", border=False):
                    r1, r2 = st.columns(2)
                    r_user = r1.text_input(t("reg_user")).strip()
                    r_name = r2.text_input(t("reg_name")).strip()
                    r_email = st.text_input(t("reg_email")).strip()
                    p1, p2 = st.columns(2)
                    r_pass = p1.text_input(t("reg_pass"), type="password")
                    r_pass2 = p2.text_input(t("reg_pass2"), type="password")
                    if st.form_submit_button(t("reg_btn"), type="primary", width="stretch"):
                        if not r_user or not r_pass:
                            st.warning(t("reg_missing"))
                        elif r_pass != r_pass2:
                            st.error(t("reg_mismatch"))
                        else:
                            ok, msg = register_user(r_user, r_pass, r_name or r_user, r_email)
                            (st.success if ok else st.error)(msg)
    st.markdown(f"<div class='footer-note'>{t('footer_note')}</div>", unsafe_allow_html=True)
    st.stop()

# ==================== 5. ข้อมูลผู้ใช้หลัง Login ====================
username = st.session_state.logged_in_user
profile = get_user_profile(username)
if profile is None:
    st.session_state.logged_in_user = None
    st.rerun()
holdings = get_portfolio(username)
watchlist = get_watchlist(username)
p_cols = t("port_cols")

port_value = 0.0
port_details = []
price_cache = {}
for item in holdings:
    _, s_info = fetch_stock(item["symbol"], period="5d")
    cur_p = s_info["price"] if s_info else item["avg_cost"]
    price_cache[item["symbol"]] = cur_p
    m_val = item["shares"] * cur_p
    cost_val = item["shares"] * item["avg_cost"]
    pnl = m_val - cost_val
    pnl_pct = (pnl / cost_val) * 100 if cost_val > 0 else 0.0
    port_value += m_val
    port_details.append({
        p_cols[0]: item["symbol"], p_cols[1]: round(item["shares"], 6),
        p_cols[2]: round(item["avg_cost"], 2), p_cols[3]: round(cur_p, 2),
        p_cols[4]: round(m_val, 2), p_cols[5]: round(pnl, 2), p_cols[6]: round(pnl_pct, 2),
    })

cash_now = float(profile["cash"])
net_worth = cash_now + port_value
total_pnl = net_worth - INITIAL_CASH
total_pnl_pct = (total_pnl / INITIAL_CASH) * 100
tx_df_all = get_transactions(username)

# ---------- แถบบน ----------
top_l, top_r, top_lang = st.columns([2.2, 2.4, 0.9], vertical_alignment="center")
top_l.markdown(f"<div class='brand'><span class='brand-logo'>{LOGO_SVG}</span>"
               f"<span class='brand-name'>{t('brand')}</span></div>", unsafe_allow_html=True)
top_r.markdown(
    f"<div class='acct'>"
    f"<div class='acct-item'><span class='acct-label'>{t('net_worth')}</span>"
    f"<span class='acct-value'>${net_worth:,.2f} <span class='{cls(total_pnl)}' style='font-size:13px'>{total_pnl_pct:+.2f}%</span></span></div>"
    f"<div class='acct-item'><span class='acct-label'>{t('cash_avail')}</span><span class='acct-value'>${cash_now:,.2f}</span></div>"
    f"<div class='acct-item'><span class='acct-label'>@{username}</span><span class='acct-value'>{profile['display_name']}</span></div>"
    f"</div>", unsafe_allow_html=True)
with top_lang:
    render_lang_switcher("main")

if "ticker_search" not in st.session_state:
    st.session_state.ticker_search = st.session_state.selected_ticker


def select_ticker(sym: str):
    st.session_state.selected_ticker = sym
    st.session_state.ticker_search = sym


def render_tape():
    items = [f"<span class='tape-k'>{t('market_us')}</span>"]
    for sym, label in [("SPY", "S&amp;P 500"), ("QQQ", "Nasdaq 100"), ("DIA", "Dow 30"), ("IWM", "Russell 2000")]:
        _, q = fetch_stock(sym, period="5d")
        if q:
            arrow = "▲" if q["change"] >= 0 else "▼"
            items.append(
                f"<div class='tape-item'><span class='tape-sym'>{sym}</span><span class='tape-name'>{label}</span>"
                f"<span>{q['price']:,.2f}</span><span class='{cls(q['change'])}' style='font-weight:600'>{arrow} {q['pct_change']:+.2f}%</span></div>")
    if len(items) > 1:
        st.markdown(f"<div class='tape'>{''.join(items)}</div>", unsafe_allow_html=True)


def quote_row(container, sym: str, key_prefix: str):
    _, q = fetch_stock(sym, period="5d")
    c1, c2 = container.columns([5, 1], vertical_alignment="center")
    if q:
        c1.markdown(
            f"<div class='wl-row'><span class='wl-sym'>{sym}</span><span class='wl-right'>"
            f"<span class='wl-px'>{q['price']:,.2f}</span><span class='wl-ch {cls(q['change'])}'>{q['pct_change']:+.2f}%</span></span></div>",
            unsafe_allow_html=True)
    else:
        c1.markdown(f"<div class='wl-row'><span class='wl-sym'>{sym}</span></div>", unsafe_allow_html=True)
    c2.button("›", key=f"{key_prefix}_{sym}", on_click=select_ticker, args=(sym,), width="stretch",
              help=f"{t('view_chart')} {sym}")


render_tape()

tab_opt, tab_explore, tab_port, tab_backtest, tab_rank, tab_me = st.tabs([
    t("tab_optimize"), t("tab_explore"), t("tab_portfolio"), t("tab_backtest"), t("tab_rank"), t("tab_me"),
])

# ==================== TAB 1: จัดสรรพอร์ต (Optimization) ====================
with tab_opt:
    steps = "".join(f"<li><b>{i + 1}</b>{s}</li>" for i, s in enumerate(t("opt_steps")))
    page_header(t("opt_title"), t("opt_sub"), f"<ol class='steps'>{steps}</ol>")

    with st.container(border=True):
        c_a, c_m = st.columns([1.3, 1], gap="large")
        with c_a:
            opt_assets = st.multiselect(t("opt_assets"), OPT_UNIVERSE, default=["AAPL", "NVDA", "MSFT", "KO", "GLD"],
                                        max_selections=10, key="opt_assets")
            s1, s2 = st.columns(2)
            opt_period = s1.selectbox(t("opt_period"), ["3y", "5y", "10y"], index=1, key="opt_period")
            train_pct = s2.slider(t("opt_train_pct"), 50, 90, 70, step=5, key="opt_train")
        with c_m:
            method_keys = ["Max Sharpe", "Min Variance", "EQUAL"]
            opt_method = st.segmented_control(t("opt_method"), method_keys, default="Max Sharpe",
                                              format_func=method_label, key="opt_method") or "Max Sharpe"
            m1, m2 = st.columns(2)
            rf_pct = m1.number_input(t("opt_rf"), 0.0, 10.0, 3.0, step=0.25, key="opt_rf")
            maxw_pct = m2.slider(t("opt_maxw"), 10, 100, 40, step=5, key="opt_maxw")

    if len(opt_assets) < 2:
        st.info(t("opt_need2"))
    else:
        try:
            with st.spinner("..."):
                res = run_optimization(tuple(opt_assets), opt_period, train_pct / 100, rf_pct / 100, maxw_pct / 100)
        except ValueError:
            res = None
            st.warning(t("opt_short"))
        except Exception as e:
            res = None
            st.error(f"{t('opt_err')} {e}")

        if res:
            d0, d_tr_end, d_te0, d1 = res["dates"]
            fmt = lambda d: pd.Timestamp(d).strftime("%d %b %Y")
            st.markdown(f"<div class='label'>{t('opt_split')}</div>"
                        f"<div class='split'>"
                        f"<div class='tr' style='flex:{train_pct}'><b>Train {train_pct}%</b><span>{fmt(d0)} – {fmt(d_tr_end)} · {t('opt_days').format(n=res['n_train'])}</span></div>"
                        f"<div class='te' style='flex:{100 - train_pct}'><b>Test {100 - train_pct}%</b><span>{fmt(d_te0)} – {fmt(d1)} · {t('opt_days').format(n=res['n_test'])}</span></div>"
                        f"</div><div class='muted' style='font-size:13px;margin-bottom:10px'>{t('opt_split_note')}</div>",
                        unsafe_allow_html=True)

            trs, tes, spy_s = res["train_stats"][opt_method], res["test_stats"][opt_method], res["test_stats"]["SPY"]
            k1, k2, k3, k4 = st.columns(4)
            k1.metric(t("opt_k_ret"), f"{trs['ret']:.2f}%", t("opt_per_year"), delta_color="off", delta_arrow="off")
            k2.metric(t("opt_k_vol"), f"{trs['vol']:.2f}%", t("opt_per_year"), delta_color="off", delta_arrow="off")
            k3.metric(t("opt_k_sharpe"), f"{trs['sharpe']:.2f} → {tes['sharpe']:.2f}")
            k4.metric(t("opt_k_test"), f"{tes['total']:+.2f}%", t("opt_spy_same").format(v=spy_s["total"]), delta_color="off", delta_arrow="off")

            f_col, w_col = st.columns([1.1, 1], gap="medium")
            with f_col:
                st.markdown(f"<div class='sec-title'>{t('opt_frontier')}</div>", unsafe_allow_html=True)
                rv, rr = res["rand"]
                fig_f = go.Figure()
                fig_f.add_trace(go.Scatter(x=rv * 100, y=rr * 100, mode="markers", name=t("opt_random"),
                                           marker=dict(size=4, color="#5D606B", opacity=0.45), hoverinfo="skip"))
                if res["frontier"]:
                    fx, fy = zip(*res["frontier"])
                    fig_f.add_trace(go.Scatter(x=np.array(fx) * 100, y=np.array(fy) * 100, mode="lines",
                                               name="Efficient Frontier", line=dict(color="#D1D4DC", width=2)))
                fig_f.add_trace(go.Scatter(x=res["vols"] * 100, y=res["mu"] * 100, mode="markers+text",
                                           name=t("opt_single"), text=res["assets"], textposition="middle right",
                                           marker=dict(symbol="square-open", size=9, color="#8C93A3"),
                                           textfont=dict(color="#B2B5BE", size=11)))
                for k, w in res["weights"].items():
                    s = res["train_stats"][k]
                    fig_f.add_trace(go.Scatter(x=[s["vol"]], y=[s["ret"]], mode="markers", name=method_label(k),
                                               marker=dict(size=14 if k == opt_method else 11, color=METHOD_COLORS[k],
                                                           line=dict(color="#0B0D12", width=2))))
                fig_f.update_layout(**PLOT_LAYOUT, height=460, margin=dict(l=10, r=10, t=10, b=10),
                                    xaxis=dict(title=t("opt_x"), gridcolor=GRID, ticksuffix="%", zeroline=False),
                                    yaxis=dict(title=t("opt_y"), gridcolor=GRID, ticksuffix="%", zeroline=False),
                                    legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, font=dict(size=11)))
                st.plotly_chart(fig_f, width="stretch")

            with w_col:
                st.markdown(f"<div class='sec-title'>{t('opt_weights')}</div>", unsafe_allow_html=True)
                w_df = pd.DataFrame({t("opt_asset_col"): res["assets"]})
                for k, w in res["weights"].items():
                    w_df[method_label(k)] = np.round(w * 100, 1)
                st.dataframe(
                    w_df, hide_index=True, width="stretch", height=min(420, 38 + 35 * len(w_df)),
                    column_config={method_label(k): st.column_config.ProgressColumn(
                        method_label(k), format="%.1f%%", min_value=0, max_value=100) for k in res["weights"]},
                )

                with st.expander(t("opt_apply").format(m=method_label(opt_method))):
                    st.caption(t("opt_apply_desc").format(cash=cash_now))
                    orders = []
                    for sym, w in zip(res["assets"], res["weights"][opt_method]):
                        amt = np.floor(cash_now * w * 100) / 100
                        if amt < 1.0:
                            continue
                        _, q = fetch_stock(sym, period="5d")
                        if q:
                            orders.append((sym, w * 100, q["price"], amt, amt / q["price"]))
                    if orders:
                        o_cols = t("opt_apply_cols")
                        st.dataframe(pd.DataFrame(orders, columns=o_cols).round({o_cols[1]: 1, o_cols[2]: 2, o_cols[3]: 2, o_cols[4]: 6}),
                                     hide_index=True, width="stretch")
                        ok_box = st.checkbox(t("opt_apply_confirm"), key="opt_apply_ok")
                        if st.button(t("opt_apply_btn"), type="primary", disabled=not ok_box, width="stretch"):
                            done = 0
                            for sym, _, px, amt, sh in orders:
                                ok, msg = execute_trade(username, "BUY", sym, px, sh, amt)
                                done += int(ok)
                                if not ok:
                                    st.error(f"{sym}: {msg}")
                            st.toast(t("opt_apply_ok").format(n=done))
                            st.rerun()
                    else:
                        st.info(t("opt_apply_none"))

            st.markdown(f"<div class='sec-title' style='margin-top:8px'>{t('opt_oos')}</div>", unsafe_allow_html=True)
            fig_o = go.Figure()
            spy_curve = res["test_curves"]["SPY"]
            fig_o.add_trace(go.Scatter(x=spy_curve.index, y=spy_curve.values, name="SPY",
                                       line=dict(color="#B2B5BE", width=1.5, dash="dash")))
            for k in ["EQUAL", "Min Variance", "Max Sharpe"]:
                c = res["test_curves"][k]
                fig_o.add_trace(go.Scatter(x=c.index, y=c.values, name=method_label(k),
                                           line=dict(color=METHOD_COLORS[k], width=3 if k == opt_method else 1.5)))
            fig_o.add_hline(y=INITIAL_CASH, line=dict(color="#5D606B", width=1, dash="dot"))
            fig_o.update_layout(**PLOT_LAYOUT, height=340, margin=dict(l=10, r=10, t=30, b=10),
                                yaxis=dict(gridcolor=GRID, tickprefix="$"), xaxis=dict(gridcolor=GRID),
                                legend=dict(orientation="h", y=1.12, x=0), hovermode="x unified")
            st.plotly_chart(fig_o, width="stretch")

            rows_m = []
            for k in ["Max Sharpe", "Min Variance", "EQUAL", "SPY"]:
                s = res["test_stats"][k]
                rows_m.append({t("opt_method_col"): method_label(k) + (" ●" if k == opt_method else ""),
                               t("opt_m_final"): round(s["final"], 2), t("opt_m_total"): round(s["total"], 2),
                               t("opt_m_ann"): round(s["ann"], 2), t("opt_m_vol"): round(s["vol"], 2),
                               t("opt_m_sharpe"): round(s["sharpe"], 2), t("opt_m_mdd"): round(s["mdd"], 2)})
            st.dataframe(pd.DataFrame(rows_m), hide_index=True, width="stretch",
                         column_config={t("opt_m_final"): st.column_config.NumberColumn(format="$%.2f")})
            st.caption(t("opt_footnote"))

# ==================== TAB 2: สำรวจ & ซื้อขาย ====================
with tab_explore:
    col_wl, col_main, col_ticket = st.columns([1.1, 3, 1.3], gap="medium")

    with col_wl:
        with st.container(border=True):
            st.markdown(f"<div class='panel-title'>{t('watchlist').strip()}</div>", unsafe_allow_html=True)
            for w_sym in watchlist:
                quote_row(st, w_sym, "wl")
        with st.container(border=True):
            st.markdown(f"<div class='panel-title'>{t('cat_label')}</div>", unsafe_allow_html=True)
            cat = st.segmented_control(t("cat_select"), list(STOCK_COLLECTIONS.keys()), default="Popular",
                                       key="cat_sel", label_visibility="collapsed") or "Popular"
            for c_sym in STOCK_COLLECTIONS[cat]:
                quote_row(st, c_sym, "cat")

    with col_main:
        s_col, p_col = st.columns([1, 1.25], vertical_alignment="bottom")
        s_col.text_input(t("search_label"), key="ticker_search", label_visibility="collapsed", placeholder=t("search_label"))
        st.session_state.selected_ticker = st.session_state.ticker_search.upper().strip() or "AAPL"
        with p_col:
            period = st.segmented_control(
                t("period_label"), ["5d", "1mo", "3mo", "6mo", "1y", "5y"],
                default="3mo", key="chart_period", label_visibility="collapsed",
            ) or "3mo"

        hist, info = fetch_stock(st.session_state.selected_ticker, period=period)

        if hist is not None and info is not None:
            up = info["change"] >= 0
            last = hist.iloc[-1]
            c_ohlc = C_UP if last["Close"] >= last["Open"] else C_DN
            with st.container(border=True):
                h1, h2 = st.columns([4, 1.2])
                h1.markdown(
                    f"<div class='quote-head'><span class='q-sym'>{info['symbol']}</span>"
                    f"<span class='q-name'>{info['name']}</span><div>"
                    f"<span class='q-price'>{info['price']:,.2f}</span><span class='muted' style='font-size:13px;margin-right:8px'>USD</span>"
                    f"<span class='q-ch {'up' if up else 'down'}'>{info['change']:+.2f} ({info['pct_change']:+.2f}%)</span></div>"
                    f"<div class='ohlc'><span>O <b style='color:{c_ohlc}'>{last['Open']:,.2f}</b></span>"
                    f"<span>H <b style='color:{c_ohlc}'>{last['High']:,.2f}</b></span>"
                    f"<span>L <b style='color:{c_ohlc}'>{last['Low']:,.2f}</b></span>"
                    f"<span>C <b style='color:{c_ohlc}'>{last['Close']:,.2f}</b></span>"
                    f"<span>{t('ohlc_vol')} <b style='color:#D1D4DC'>{int(last['Volume']):,}</b></span></div></div>",
                    unsafe_allow_html=True,
                )
                is_fav = info["symbol"] in watchlist
                if h2.button(("★ " + t("remove_fav")) if is_fav else ("☆ " + t("add_fav")), width="stretch", key="btn_fav"):
                    toggle_watchlist(username, info["symbol"])
                    st.rerun()

                fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.8, 0.2], vertical_spacing=0.02)
                fig.add_trace(go.Candlestick(
                    x=hist.index, open=hist["Open"], high=hist["High"], low=hist["Low"], close=hist["Close"],
                    increasing=dict(line=dict(color=C_UP), fillcolor=C_UP),
                    decreasing=dict(line=dict(color=C_DN), fillcolor=C_DN), name=info["symbol"],
                ), row=1, col=1)
                vol_colors = [C_UP if c >= o else C_DN for c, o in zip(hist["Close"], hist["Open"])]
                fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], marker_color=vol_colors, opacity=0.45, name="Volume"), row=2, col=1)
                fig.add_hline(y=info["price"], line=dict(color=C_UP if up else C_DN, width=1, dash="dot"), row=1, col=1)
                fig.update_layout(**PLOT_LAYOUT, height=440, showlegend=False,
                                  margin=dict(l=6, r=56, t=6, b=6), xaxis_rangeslider_visible=False)
                fig.update_xaxes(gridcolor=GRID, showspikes=True, spikecolor="#5D606B", spikethickness=1)
                fig.update_yaxes(gridcolor=GRID, side="right")
                st.plotly_chart(fig, width="stretch")

            cur_pos_m = next((x for x in port_details if x[p_cols[0]] == info["symbol"]), None)
            m1, m2, m3, m4 = st.columns(4)
            m1.metric(t("w52h"), f"${info['high_52']:,.2f}")
            m2.metric(t("w52l"), f"${info['low_52']:,.2f}")
            m3.metric(t("vol_lbl"), f"{hist['Volume'].iloc[-1] / 1e6:,.2f}M")
            if cur_pos_m:
                m4.metric(t("your_pnl"), signed_usd(cur_pos_m[p_cols[5]]), f"{cur_pos_m[p_cols[6]]:+.2f}%")
            else:
                m4.metric(t("your_pnl"), "—")
        else:
            st.error(t("not_found").format(sym=st.session_state.selected_ticker))

        pos_tab, ord_tab = st.tabs([t("port_list"), t("tx_title")])
        with pos_tab:
            if port_details:
                st.dataframe(pd.DataFrame(port_details), width="stretch", hide_index=True)
            else:
                st.caption(t("no_port"))
        with ord_tab:
            if not tx_df_all.empty:
                st.dataframe(tx_df_all.head(10), width="stretch", hide_index=True)
            else:
                st.caption(t("no_tx"))

    with col_ticket:
        with st.container(border=True):
            if hist is not None and info is not None:
                cur_price = float(info["price"])
                cur_pos = next((x for x in holdings if x["symbol"] == info["symbol"]), None)
                owned_sh = float(cur_pos["shares"]) if cur_pos else 0.0
                owned_usd = owned_sh * cur_price

                st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:baseline'>"
                            f"<span class='sec-title'>{t('trade_box')} · {info['symbol']}</span>"
                            f"<span class='muted num' style='font-size:13px'>@ ${cur_price:,.2f}</span></div>"
                            f"<div class='num' style='display:grid;grid-template-columns:1fr auto;gap:6px 10px;font-size:13px;margin:4px 0 10px'>"
                            f"<span class='muted'>{t('cash_avail')}</span><b style='color:#F2F3F5;text-align:right'>${cash_now:,.2f}</b>"
                            f"<span class='muted'>{t('held_label')}</span><b style='color:#F2F3F5;text-align:right'>{owned_sh:.4f} {t('shares_unit')}</b></div>",
                            unsafe_allow_html=True)

                buy_label, sell_label = t("buy_opt"), t("sell_opt")
                side = st.segmented_control(t("order_side"), [buy_label, sell_label], default=buy_label,
                                            key="trade_side", label_visibility="collapsed") or buy_label

                if side == buy_label:
                    if cash_now >= 1.0:
                        if "buy_usd_input" not in st.session_state:
                            st.session_state.buy_usd_input = min(100.0, cash_now)
                        q1, q2 = st.columns(2)
                        q3, q4 = st.columns(2)
                        for col, label, amt in [(q1, "$50", 50.0), (q2, "$100", 100.0), (q3, "$250", 250.0), (q4, t("filter_all"), cash_now)]:
                            if col.button(label, key=f"qb_{label}", width="stretch"):
                                st.session_state.buy_usd_input = min(amt, cash_now)
                                st.rerun()
                        st.session_state.buy_usd_input = min(max(1.0, float(st.session_state.buy_usd_input)), cash_now)
                        usd_amount = st.number_input(t("buy_usd_lbl"), min_value=1.0, max_value=cash_now, step=10.0, key="buy_usd_input")
                        est_shares = usd_amount / cur_price
                        st.markdown(
                            f"<div class='num' style='display:grid;grid-template-columns:1fr auto;gap:6px 10px;font-size:13px;"
                            f"background:#0B0D12;border:1px solid #2A2E39;border-radius:8px;padding:10px 12px;margin:4px 0 10px'>"
                            f"<span class='muted'>{t('buy_est_sh')}</span><b style='text-align:right;color:#F2F3F5'>{est_shares:.6f}</b>"
                            f"<span class='muted'>{t('buy_rem_cash')}</span><b style='text-align:right;color:#F2F3F5'>${cash_now - usd_amount:,.2f}</b></div>",
                            unsafe_allow_html=True)
                        if st.button(f"{t('confirm_buy')} {info['symbol']}", type="primary", width="stretch", key="btn_confirm_buy"):
                            ok, msg = execute_trade(username, "BUY", info["symbol"], cur_price, est_shares, usd_amount)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                    else:
                        st.warning(t("no_cash"))
                else:
                    if owned_sh > 0:
                        opt_amt, opt_25, opt_50, opt_100 = t("sell_amt_opt"), t("sell_25_opt"), t("sell_50_opt"), t("sell_100_opt")
                        sell_type = st.selectbox(t("sell_type_lbl"), [opt_amt, opt_25, opt_50, opt_100], key="sell_type_select")
                        if sell_type == opt_amt:
                            sell_usd = st.number_input(t("sell_usd_lbl"), min_value=0.01, max_value=max(0.01, owned_usd),
                                                       value=max(0.01, owned_usd), step=10.0, key="sell_usd_input")
                            sell_sh = sell_usd / cur_price
                        else:
                            frac = {opt_25: 0.25, opt_50: 0.5, opt_100: 1.0}[sell_type]
                            sell_usd, sell_sh = owned_usd * frac, owned_sh * frac
                        st.markdown(
                            f"<div class='num' style='display:grid;grid-template-columns:1fr auto;gap:6px 10px;font-size:13px;"
                            f"background:#0B0D12;border:1px solid #2A2E39;border-radius:8px;padding:10px 12px;margin:4px 0 10px'>"
                            f"<span class='muted'>{t('sell_action')}</span><b style='text-align:right;color:#F2F3F5'>{sell_sh:.6f} {t('shares_unit')}</b>"
                            f"<span class='muted'>{t('sell_add_cash')}</span><b style='text-align:right;color:#F2F3F5'>+${sell_usd:,.2f}</b></div>",
                            unsafe_allow_html=True)
                        if st.button(f"{t('confirm_sell')} {info['symbol']}", type="primary", width="stretch", key="btn_confirm_sell"):
                            ok, msg = execute_trade(username, "SELL", info["symbol"], cur_price, sell_sh, sell_usd)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                    else:
                        st.warning(t("no_shares").format(sym=info["symbol"]))
            else:
                st.info(t("pick_stock_hint"))

# ==================== TAB 3: พอร์ตของฉัน (สินทรัพย์ + ประวัติ) ====================
with tab_port:
    page_header(t("tab_portfolio"), t("pf_sub"))
    m1, m2, m3 = st.columns(3)
    m1.metric(t("m_net_worth"), f"${net_worth:,.2f}", f"{signed_usd(total_pnl)} ({total_pnl_pct:+.2f}%) {t('from_start')}")
    m2.metric(t("m_cash"), f"${cash_now:,.2f}", t("pct_of_port").format(p=cash_now / net_worth * 100 if net_worth else 0), delta_color="off", delta_arrow="off")
    m3.metric(t("m_stocks"), f"${port_value:,.2f}", t("pct_of_port").format(p=port_value / net_worth * 100 if net_worth else 0), delta_color="off", delta_arrow="off")

    if port_details:
        a_col1, a_col2 = st.columns([2, 1], gap="medium")
        with a_col1:
            st.markdown(f"<div class='sec-title'>{t('port_list')}</div>", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame(port_details), width="stretch", hide_index=True,
                column_config={
                    p_cols[2]: st.column_config.NumberColumn(format="$%.2f"),
                    p_cols[3]: st.column_config.NumberColumn(format="$%.2f"),
                    p_cols[4]: st.column_config.NumberColumn(format="$%.2f"),
                    p_cols[5]: st.column_config.NumberColumn(format="%+.2f"),
                    p_cols[6]: st.column_config.NumberColumn(format="%+.2f%%"),
                },
            )
        with a_col2:
            st.markdown(f"<div class='sec-title'>{t('alloc_title')}</div>", unsafe_allow_html=True)
            labels = [r[p_cols[0]] for r in port_details] + [t("cash_asset")]
            values = [r[p_cols[4]] for r in port_details] + [cash_now]
            colors = (ALLOC_COLORS[:-1] * 3)[:len(port_details)] + [ALLOC_COLORS[-1]]
            fig_pie = go.Figure(go.Pie(labels=labels, values=values, hole=0.68, sort=False,
                                       marker=dict(colors=colors, line=dict(color="#131722", width=2)),
                                       textinfo="none", hovertemplate="%{label}: $%{value:,.2f} (%{percent})<extra></extra>"))
            fig_pie.update_layout(**PLOT_LAYOUT, height=320, margin=dict(l=10, r=10, t=10, b=10),
                                  legend=dict(orientation="v", x=1.0, y=0.5),
                                  annotations=[dict(text=f"<b>${net_worth:,.0f}</b>", showarrow=False,
                                                    font=dict(size=18, color="#F2F3F5"))])
            st.plotly_chart(fig_pie, width="stretch")
    else:
        st.info(t("no_port"))

    h_l, h_r = st.columns([3, 1.2], vertical_alignment="bottom")
    h_l.markdown(f"<div class='sec-title' style='margin-top:12px'>{t('tx_title')} <span class='muted'>{len(tx_df_all)}</span></div>",
                 unsafe_allow_html=True)
    with h_r:
        tx_filter = st.segmented_control("filter", ["ALL", "BUY", "SELL"], default="ALL", key="tx_filter",
                                         format_func=lambda x: t("filter_all") if x == "ALL" else (t("buy_opt") if x == "BUY" else t("sell_opt")),
                                         label_visibility="collapsed") or "ALL"
    if not tx_df_all.empty:
        tx_cols = t("tx_cols")
        df_show = tx_df_all if tx_filter == "ALL" else tx_df_all[tx_df_all[tx_cols[1]] == tx_filter]
        st.dataframe(df_show, width="stretch", hide_index=True,
                     column_config={tx_cols[3]: st.column_config.NumberColumn(format="$%.2f"),
                                    tx_cols[5]: st.column_config.NumberColumn(format="$%.2f")})
    else:
        st.info(t("no_tx"))

# ==================== TAB 4: Backtest ====================
with tab_backtest:
    page_header(t("bt_title"), t("bt_desc"))
    with st.container(border=True):
        b_l, b_r = st.columns([3, 1])
        bt_tickers = b_l.multiselect(t("bt_pick"), options=["AAPL", "NVDA", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "KO", "QQQ"],
                                     default=["AAPL", "NVDA", "MSFT"], max_selections=6, key="bt_tickers_sel")
        with b_r:
            bt_period = st.segmented_control(t("bt_period"), ["6mo", "1y", "2y", "5y"], default="1y", key="bt_period_sel") or "1y"

    if bt_tickers:
        try:
            all_syms = sorted(set(bt_tickers + ["SPY"]))
            prices_df = fetch_backtest_prices(all_syms, period=bt_period)
            if not prices_df.empty:
                rets_bt = prices_df.pct_change().dropna()
                port_curve, port_s = perf_stats(rets_bt[bt_tickers].mean(axis=1))
                spy_curve, spy_s = perf_stats(rets_bt["SPY"])

                b1, b2, b3 = st.columns(3)
                b1.metric(t("bt_m_port"), f"${port_s['final']:,.2f}", f"{port_s['total']:+.2f}%")
                b2.metric(t("bt_m_spy"), f"${spy_s['final']:,.2f}", f"{spy_s['total']:+.2f}%")
                b3.metric(t("bt_m_alpha"), f"{port_s['total'] - spy_s['total']:+.2f}%")

                g_l, g_r = st.columns([2.2, 1], gap="medium")
                with g_l:
                    fig_bt = go.Figure()
                    fig_bt.add_trace(go.Scatter(x=port_curve.index, y=port_curve.values, name=t("bt_curve_port"),
                                                line=dict(color=C_ACC, width=2.5), fill="tozeroy", fillcolor="rgba(41,98,255,0.08)"))
                    fig_bt.add_trace(go.Scatter(x=spy_curve.index, y=spy_curve.values, name=t("bt_curve_spy"),
                                                line=dict(color="#B2B5BE", width=1.5, dash="dash")))
                    fig_bt.add_hline(y=INITIAL_CASH, line=dict(color="#5D606B", width=1, dash="dot"))
                    lo = min(port_curve.min(), spy_curve.min()) * 0.97
                    hi = max(port_curve.max(), spy_curve.max()) * 1.03
                    fig_bt.update_layout(**PLOT_LAYOUT, height=360, margin=dict(l=10, r=10, t=30, b=10),
                                         yaxis=dict(gridcolor=GRID, tickprefix="$", range=[lo, hi], title=t("bt_y_axis")),
                                         xaxis=dict(gridcolor=GRID), legend=dict(orientation="h", y=1.12), hovermode="x unified")
                    st.plotly_chart(fig_bt, width="stretch")
                with g_r:
                    st.markdown(f"<div class='sec-title'>{t('bt_stats')}</div>", unsafe_allow_html=True)
                    stat_rows = [
                        (t("opt_m_final"), f"${port_s['final']:,.2f}", f"${spy_s['final']:,.2f}"),
                        (t("opt_m_total"), f"{port_s['total']:+.2f}%", f"{spy_s['total']:+.2f}%"),
                        (t("opt_m_vol"), f"{port_s['vol']:.2f}%", f"{spy_s['vol']:.2f}%"),
                        (t("opt_m_mdd"), f"{port_s['mdd']:.2f}%", f"{spy_s['mdd']:.2f}%"),
                        (t("opt_m_sharpe"), f"{port_s['sharpe']:.2f}", f"{spy_s['sharpe']:.2f}"),
                    ]
                    st.dataframe(pd.DataFrame(stat_rows, columns=[t("bt_metric"), t("bt_port"), "SPY"]),
                                 hide_index=True, width="stretch")
        except Exception as e:
            st.warning(f"{t('bt_err')} {e}")
    else:
        st.info(t("bt_empty"))

# ==================== TAB 5: Leaderboard ====================
with tab_rank:
    all_users, all_ports = get_all_users_holdings()
    for sym in {p[1] for p in all_ports}:
        if sym not in price_cache:
            _, s_inf = fetch_stock(sym, period="5d")
            price_cache[sym] = s_inf["price"] if s_inf else None

    user_port_map = {}
    for u_name, sym, sh, avg_c in all_ports:
        p_now = price_cache.get(sym) or avg_c
        user_port_map[u_name] = user_port_map.get(u_name, 0.0) + sh * p_now

    ranking = sorted(
        [(u, d or u, c + user_port_map.get(u, 0.0)) for u, d, c in all_users],
        key=lambda x: x[2], reverse=True,
    )
    my_rank = next((i + 1 for i, r in enumerate(ranking) if r[0] == username), None)
    page_header(t("rank_title"), t("rank_desc"),
                f"<div class='num' style='background:#131722;border:1px solid #2A2E39;border-radius:10px;padding:10px 16px;font-size:13px;color:#B2B5BE'>"
                f"{t('rank_you')} <b style='font-size:18px;color:#F2F3F5;margin:0 4px'>#{my_rank}</b>{t('rank_of').format(n=len(ranking))}</div>" if my_rank else "")

    if ranking:
        medal = ["#F7B500", "#B2B5BE", "#C97B3D"]
        pods = []
        for i in [1, 0, 2]:
            if i < len(ranking):
                u, d, nw = ranking[i]
                ret = (nw / INITIAL_CASH - 1) * 100
                pods.append(f"<div class='pod{' first' if i == 0 else ''}'><span class='rk' style='background:{medal[i]}'>{i + 1}</span>"
                            f"<span class='av' style='border:2px solid {medal[i]}'>{d[:1].upper()}</span>"
                            f"<span class='nm'>{d}</span><span class='un'>@{u}</span>"
                            f"<span class='rt {cls(ret)}'>{ret:+.2f}%</span><span class='nw'>${nw:,.2f}</span></div>")
        st.markdown(f"<div class='podium'>{''.join(pods)}</div>", unsafe_allow_html=True)

        rank_rows = []
        for i, (u, d, nw) in enumerate(ranking):
            rank_rows.append({
                t("rank_col"): ["🥇", "🥈", "🥉"][i] + f" {i + 1}" if i < 3 else f"{i + 1}",
                t("investor_col"): f"{d} (@{u})" + (f" {t('you_tag')}" if u == username else ""),
                t("nw_col"): round(nw, 2), t("pnl_usd_col"): round(nw - INITIAL_CASH, 2),
                t("ret_pct_col"): round((nw / INITIAL_CASH - 1) * 100, 2),
            })
        df_rank = pd.DataFrame(rank_rows)
        me_idx = my_rank - 1 if my_rank else -1
        styled = df_rank.style.apply(
            lambda row: ["background-color: rgba(41,98,255,0.16)" if row.name == me_idx else "" for _ in row], axis=1
        ).format({t("nw_col"): "${:,.2f}", t("pnl_usd_col"): "{:+,.2f}", t("ret_pct_col"): "{:+.2f}%"})
        st.dataframe(styled, width="stretch", hide_index=True)

# ==================== TAB 6: โปรไฟล์ ====================
with tab_me:
    tx_count = len(tx_df_all)
    st.markdown(
        f"<div class='me-card'><span class='me-av'>{(profile['display_name'] or username)[:1].upper()}</span>"
        f"<div><div class='me-name'>{profile['display_name']}</div>"
        f"<div class='me-sub'>@{username} · {t('member_since')} {(profile['created_at'] or '')[:10]}</div></div>"
        f"<div class='me-stats'><div><span>{t('net_worth')}</span><b>${net_worth:,.2f}</b></div>"
        f"<div><span>{t('ret_pct_col')}</span><b class='{cls(total_pnl)}'>{total_pnl_pct:+.2f}%</b></div></div></div>",
        unsafe_allow_html=True)

    st.markdown(f"<div class='sec-title'>{t('ach_title')}</div>", unsafe_allow_html=True)
    badges = [
        (t("b1_t"), t("b1_d"), min(tx_count, 1), 1),
        (t("b2_t"), t("b2_d"), min(len(holdings), 3), 3),
        (t("b3_t"), t("b3_d"), None, None),
        (t("b4_t"), t("b4_d"), min(tx_count, 10), 10),
    ]
    b_cols = st.columns(4)
    for col, (b_title, b_desc, cur, goal) in zip(b_cols, badges):
        unlocked = (total_pnl_pct >= 5.0) if goal is None else cur >= goal
        if unlocked:
            foot = f"<span class='b-ok'>✓ {t('unlocked').replace('✅ ', '')}</span>"
        elif goal is None:
            foot = (f"<div class='bar-lbl'><span>{t('progress')}</span><span>{total_pnl_pct:+.2f}% / +5%</span></div>"
                    f"<div class='bar'><i style='width:{max(0, min(100, total_pnl_pct / 5 * 100)):.0f}%'></i></div>")
        else:
            foot = (f"<div class='bar-lbl'><span>{t('progress')}</span><span>{cur}/{goal}</span></div>"
                    f"<div class='bar'><i style='width:{cur / goal * 100:.0f}%'></i></div>")
        col.markdown(f"<div class='badge{'' if unlocked else ' locked'}'><span class='b-t'>{b_title}</span>"
                     f"<span class='b-d'>{b_desc}</span>{foot}</div>", unsafe_allow_html=True)

    st.write("")
    p_col1, p_col2 = st.columns([1.6, 1], gap="medium")
    with p_col1:
        with st.container(border=True):
            st.markdown(f"<div class='sec-title'>{t('acct_info')}</div>", unsafe_allow_html=True)
            with st.form("profile_form", border=False):
                f1, f2 = st.columns(2)
                f1.text_input(t("user_locked"), value=profile["username"], disabled=True)
                new_display = f2.text_input(t("disp_lbl"), value=profile["display_name"] or "")
                new_email = st.text_input(t("email_lbl"), value=profile["email"] or "")
                if st.form_submit_button(t("save_prof"), type="primary"):
                    update_profile(username, new_display, new_email)
                    st.success(t("prof_saved"))
                    st.rerun()
    with p_col2:
        with st.container(border=True):
            st.markdown(f"<div class='sec-title'>{t('acct_mgmt')}</div><div class='muted' style='font-size:13px;margin-bottom:8px'>{t('reset_desc')}</div>",
                        unsafe_allow_html=True)
            confirm_reset = st.checkbox(t("reset_confirm"), key="chk_reset")
            if st.button(t("reset_btn"), width="stretch", key="btn_reset_acct", disabled=not confirm_reset):
                reset_account(username)
                st.success(t("reset_ok"))
                st.rerun()
            st.divider()
            if st.button(t("logout_btn"), width="stretch", key="btn_logout"):
                st.session_state.logged_in_user = None
                st.rerun()
