import streamlit as st
import psycopg2
import hashlib
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Stock Simulator", page_icon="💸", layout="wide")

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

st.markdown("""
<style>
    .stApp { background-color: #0E1117; color: #FAFAFA; }
    div[data-testid="stMetricValue"] { font-size: 24px; color: #00E676; }
    .dime-card {
        background-color: #161B22;
        padding: 16px;
        border-radius: 14px;
        border: 1px solid #30363D;
        margin-bottom: 12px;
    }
    .stock-pill {
        background-color: #1F242D;
        padding: 10px 12px;
        border-radius: 10px;
        border-left: 4px solid #00E676;
        margin-bottom: 6px;
    }
    .badge-box {
        background-color: #1C2331;
        border: 1px solid #2E3A4E;
        border-radius: 10px;
        padding: 10px 12px;
        text-align: center;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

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

# ==================== 3. หน้า Login / Register ====================
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "selected_ticker" not in st.session_state:
    st.session_state.selected_ticker = "AAPL"

if st.session_state.logged_in_user is None:
    _, col_auth, _ = st.columns([1, 1.4, 1])
    with col_auth:
        render_lang_switcher("auth")
        st.markdown(f"<h1 style='text-align: center; color: #00E676;'>{t('app_heading')}</h1>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align: center; color: #8B949E;'>{t('login_subtitle')}</p>", unsafe_allow_html=True)

        auth_tab1, auth_tab2 = st.tabs([t("auth_login_tab"), t("auth_register_tab")])

        with auth_tab1:
            with st.form("login_form"):
                l_user = st.text_input(t("username")).strip()
                l_pass = st.text_input(t("password"), type="password")
                if st.form_submit_button(t("login_btn"), type="primary", use_container_width=True):
                    if authenticate_user(l_user, l_pass):
                        st.session_state.logged_in_user = l_user
                        st.rerun()
                    else:
                        st.error(t("login_err"))

        with auth_tab2:
            with st.form("register_form"):
                r_user = st.text_input(t("reg_user")).strip()
                r_name = st.text_input(t("reg_name")).strip()
                r_email = st.text_input(t("reg_email")).strip()
                r_pass = st.text_input(t("reg_pass"), type="password")
                r_pass2 = st.text_input(t("reg_pass2"), type="password")
                if st.form_submit_button(t("reg_btn"), type="primary", use_container_width=True):
                    if not r_user or not r_pass:
                        st.warning(t("reg_missing"))
                    elif r_pass != r_pass2:
                        st.error(t("reg_mismatch"))
                    else:
                        ok, msg = register_user(r_user, r_pass, r_name or r_user, r_email)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
    st.stop()

# ==================== 4. หน้าหลักหลัง Login สำเร็จ ====================
username = st.session_state.logged_in_user
profile = get_user_profile(username)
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
        p_cols[0]: item["symbol"],
        p_cols[1]: round(item["shares"], 6),
        p_cols[2]: round(item["avg_cost"], 2),
        p_cols[3]: round(cur_p, 2),
        p_cols[4]: round(m_val, 2),
        p_cols[5]: round(pnl, 2),
        p_cols[6]: round(pnl_pct, 2)
    })

net_worth = profile["cash"] + port_value
total_pnl = net_worth - INITIAL_CASH
total_pnl_pct = (total_pnl / INITIAL_CASH) * 100

top_col1, top_col2, top_col3 = st.columns([1.8, 1.5, 0.9])
with top_col1:
    st.markdown(f"### 👋 {t('greeting')}, **{profile['display_name']}** (`@{username}`)")
with top_col2:
    st.markdown(
        f"<div style='background-color:#161B22; padding:8px 12px; border-radius:10px; border:1px solid #30363D;'>"
        f"{t('net_worth')}: <b style='color:#00E676; font-size:17px;'>${net_worth:,.2f}</b> ({total_pnl_pct:+.2f}%)<br>"
        f"<span style='font-size:12px; color:#8B949E;'>{t('cash_avail')}: ${profile['cash']:,.2f}</span>"
        f"</div>",
        unsafe_allow_html=True
    )
with top_col3:
    render_lang_switcher("main")

tab_explore, tab_assets, tab_history, tab_backtest, tab_rank, tab_me = st.tabs([
    t("tab_explore"),
    t("tab_assets"),
    t("tab_history"),
    t("tab_backtest"),
    t("tab_rank"),
    t("tab_me")
])

# ==================== TAB 1: สำรวจ & ซื้อขาย ====================
with tab_explore:
    if watchlist:
        st.markdown(f"##### {t('watchlist')}")
        w_cols = st.columns(3)
        for i, w_sym in enumerate(watchlist):
            _, w_info = fetch_stock(w_sym, period="5d")
            with w_cols[i % 3]:
                if w_info:
                    w_col = "#00E676" if w_info["change"] >= 0 else "#FF5252"
                    st.markdown(f"**{w_sym}** `${w_info['price']:,.2f}` <span style='color:{w_col}; font-size:12px;'>({w_info['pct_change']:+.2f}%)</span>", unsafe_allow_html=True)
                if st.button(t("view_chart"), key=f"wl_{w_sym}", use_container_width=True):
                    st.session_state.selected_ticker = w_sym

    st.divider()

    selected_cat = st.segmented_control(
        t("cat_label"),
        options=list(STOCK_COLLECTIONS.keys()),
        default=list(STOCK_COLLECTIONS.keys())[0],
        key="cat_seg"
    ) if hasattr(st, "segmented_control") else st.selectbox(t("cat_select"), list(STOCK_COLLECTIONS.keys()), key="cat_sel")

    rec_tickers = STOCK_COLLECTIONS[selected_cat]
    rec_cols = st.columns(3)
    for idx, sym in enumerate(rec_tickers):
        _, r_info = fetch_stock(sym, period="5d")
        with rec_cols[idx % 3]:
            if r_info:
                color = "#00E676" if r_info["change"] >= 0 else "#FF5252"
                st.markdown(f"""
                <div class="stock-pill" style="border-left-color: {color};">
                    <b>{sym}</b><br>
                    <span style="font-size:15px;">${r_info['price']:,.2f}</span><br>
                    <span style="color:{color}; font-size:12px;">{r_info['pct_change']:+.2f}%</span>
                </div>
                """, unsafe_allow_html=True)
            if st.button(f"{t('select_sym')} {sym}", key=f"cat_{sym}", use_container_width=True):
                st.session_state.selected_ticker = sym

    st.divider()

    c_search, c_period = st.columns([3, 1])
    with c_search:
        search_input = st.text_input(t("search_label"), value=st.session_state.selected_ticker, key="ticker_search").upper().strip()
        if search_input:
            st.session_state.selected_ticker = search_input
    with c_period:
        period = st.selectbox(t("period_label"), ["5d", "1mo", "3mo", "6mo", "1y", "5y"], index=1, key="chart_period")

    hist, info = fetch_stock(st.session_state.selected_ticker, period=period)

    col_chart, col_order = st.columns([2, 1])

    with col_chart:
        if hist is not None and info is not None:
            head_c1, head_c2 = st.columns([3, 1])
            with head_c1:
                st.markdown(f"### {info['name']} (`{info['symbol']}`)")
            with head_c2:
                is_fav = info["symbol"] in watchlist
                fav_label = t("remove_fav") if is_fav else t("add_fav")
                if st.button(fav_label, use_container_width=True, key="btn_fav"):
                    toggle_watchlist(username, info["symbol"])
                    st.rerun()

            m1, m2, m3 = st.columns(3)
            m1.metric(t("last_price"), f"${info['price']:,.2f}", f"{info['change']:+.2f} ({info['pct_change']:+.2f}%)")
            m2.metric("52W High", f"${info['high_52']:,.2f}")
            m3.metric("52W Low", f"${info['low_52']:,.2f}")

            close_series = hist["Close"]
            if isinstance(close_series, pd.DataFrame):
                close_series = close_series.iloc[:, 0]
            close_series = close_series.dropna()

            line_col = "#00E676" if info["change"] >= 0 else "#FF5252"
            y_min = float(close_series.min()) * 0.98
            y_max = float(close_series.max()) * 1.02

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=close_series.index,
                y=close_series.values,
                mode="lines",
                line=dict(color=line_col, width=2.5),
                name=info["symbol"]
            ))
            fig.update_layout(
                template="plotly_dark",
                height=280,
                margin=dict(l=10, r=10, t=15, b=10),
                yaxis=dict(range=[y_min, y_max], title="USD ($)"),
                xaxis=dict(title="")
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.error(t("not_found").format(sym=st.session_state.selected_ticker))

    with col_order:
        st.markdown('<div class="dime-card">', unsafe_allow_html=True)
        st.subheader(t("trade_box"))

        if hist is not None and info is not None:
            cur_price = float(info["price"])
            cash_now = float(profile["cash"])
            cur_pos = next((x for x in holdings if x["symbol"] == info["symbol"]), None)
            owned_sh = float(cur_pos["shares"]) if cur_pos else 0.0
            owned_usd = owned_sh * cur_price

            st.caption(f"**{info['symbol']}** @ **${cur_price:,.2f}**")
            st.caption(f"{t('cash_avail')}: **${cash_now:,.2f}** | {t('held_label')}: **{owned_sh:.6f}** {t('shares_unit')}")

            buy_label = t("buy_opt")
            sell_label = t("sell_opt")
            side = st.radio(t("order_side"), [buy_label, sell_label], horizontal=True, key="trade_side")

            if side == buy_label:
                if cash_now >= 1.0:
                    if "buy_usd_input" not in st.session_state:
                        st.session_state.buy_usd_input = min(100.0, cash_now)

                    qb1, qb2, qb3, qb4 = st.columns(4)
                    if qb1.button("$50", key="qb_50", use_container_width=True):
                        st.session_state.buy_usd_input = min(50.0, cash_now)
                        st.rerun()
                    if qb2.button("$100", key="qb_100", use_container_width=True):
                        st.session_state.buy_usd_input = min(100.0, cash_now)
                        st.rerun()
                    if qb3.button("$500", key="qb_500", use_container_width=True):
                        st.session_state.buy_usd_input = min(500.0, cash_now)
                        st.rerun()
                    if qb4.button("All-in", key="qb_all", use_container_width=True):
                        st.session_state.buy_usd_input = cash_now
                        st.rerun()

                    st.session_state.buy_usd_input = min(max(1.0, float(st.session_state.buy_usd_input)), cash_now)
                    usd_amount = st.number_input(
                        t("buy_usd_lbl"),
                        min_value=1.0,
                        max_value=cash_now,
                        step=10.0,
                        key="buy_usd_input"
                    )
                    est_shares = usd_amount / cur_price
                    rem_cash_after = cash_now - usd_amount

                    st.markdown(
                        f"**{t('buy_sum_title')}** {t('buy_est_sh')} **{est_shares:.6f}** {t('shares_unit')}<br>"
                        f"<span style='font-size:13px; color:#8B949E;'>{t('buy_rem_cash')} ${rem_cash_after:,.2f}</span>",
                        unsafe_allow_html=True
                    )

                    if st.button(t("confirm_buy"), type="primary", use_container_width=True, key="btn_confirm_buy"):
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
                    opt_amt = t("sell_amt_opt")
                    opt_25 = t("sell_25_opt")
                    opt_50 = t("sell_50_opt")
                    opt_100 = t("sell_100_opt")
                    sell_type = st.selectbox(
                        t("sell_type_lbl"),
                        [opt_amt, opt_25, opt_50, opt_100],
                        key="sell_type_select"
                    )
                    if sell_type == opt_amt:
                        sell_usd = st.number_input(
                            t("sell_usd_lbl"),
                            min_value=0.01,
                            max_value=max(0.01, owned_usd),
                            value=max(0.01, owned_usd),
                            step=10.0,
                            key="sell_usd_input"
                        )
                        sell_sh = sell_usd / cur_price
                    elif sell_type == opt_25:
                        sell_usd = owned_usd * 0.25
                        sell_sh = owned_sh * 0.25
                    elif sell_type == opt_50:
                        sell_usd = owned_usd * 0.5
                        sell_sh = owned_sh * 0.5
                    else:
                        sell_usd = owned_usd
                        sell_sh = owned_sh

                    st.markdown(
                        f"**{t('sell_sum_title')}** {t('sell_action')} **{sell_sh:.6f}** {t('shares_unit')} (~**${sell_usd:,.2f}**)<br>"
                        f"<span style='font-size:13px; color:#8B949E;'>{t('sell_add_cash')} +${sell_usd:,.2f}</span>",
                        unsafe_allow_html=True
                    )

                    if st.button(t("confirm_sell"), type="primary", use_container_width=True, key="btn_confirm_sell"):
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

        st.markdown('</div>', unsafe_allow_html=True)

# ==================== TAB 2: สินทรัพย์ของฉัน ====================
with tab_assets:
    st.subheader(t("assets_title"))
    m1, m2, m3 = st.columns(3)
    m1.metric(t("m_net_worth"), f"${net_worth:,.2f}", f"{total_pnl:+.2f} ({total_pnl_pct:+.2f}%)")
    m2.metric(t("m_cash"), f"${profile['cash']:,.2f}")
    m3.metric(t("m_stocks"), f"${port_value:,.2f}")

    st.divider()
    if port_details:
        df_assets = pd.DataFrame(port_details)
        a_col1, a_col2 = st.columns([2, 1])
        with a_col1:
            st.markdown(f"#### {t('port_list')}")
            st.dataframe(df_assets, use_container_width=True, hide_index=True)
        with a_col2:
            st.markdown(f"#### {t('alloc_title')}")
            a_col_name = t("asset_col")
            v_col_name = t("val_col")
            pie_data = pd.DataFrame(
                [{a_col_name: t("cash_asset"), v_col_name: profile["cash"]}]
                + [{a_col_name: r[p_cols[0]], v_col_name: r[p_cols[4]]} for r in port_details]
            )
            fig_pie = px.pie(pie_data, values=v_col_name, names=a_col_name, hole=0.45)
            fig_pie.update_layout(template="plotly_dark", height=280, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.info(t("no_port"))

# ==================== TAB 3: รายการซื้อขาย ====================
with tab_history:
    st.subheader(t("tx_title"))
    df_tx = get_transactions(username)
    if not df_tx.empty:
        st.dataframe(df_tx, use_container_width=True, hide_index=True)
    else:
        st.info(t("no_tx"))

# ==================== TAB 4: Backtest ====================
with tab_backtest:
    st.subheader(t("bt_title"))
    st.caption(t("bt_desc"))

    bt_tickers = st.multiselect(
        t("bt_pick"),
        options=["AAPL", "NVDA", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "KO", "QQQ"],
        default=["AAPL", "NVDA", "MSFT"],
        key="bt_tickers_sel"
    )
    bt_period = st.selectbox(t("bt_period"), ["6mo", "1y", "2y", "5y"], index=1, key="bt_period_sel")

    if bt_tickers:
        try:
            all_syms = list(set(bt_tickers + ["SPY"]))
            prices_df = fetch_backtest_prices(all_syms, period=bt_period)
            if not prices_df.empty:
                norm_df = prices_df / prices_df.iloc[0]
                port_curve = norm_df[bt_tickers].mean(axis=1) * INITIAL_CASH
                spy_curve = norm_df["SPY"] * INITIAL_CASH

                final_port = float(port_curve.iloc[-1])
                final_spy = float(spy_curve.iloc[-1])
                port_ret = ((final_port - INITIAL_CASH) / INITIAL_CASH) * 100
                spy_ret = ((final_spy - INITIAL_CASH) / INITIAL_CASH) * 100

                b1, b2, b3 = st.columns(3)
                b1.metric(t("bt_m_port"), f"${final_port:,.2f}", f"{port_ret:+.2f}%")
                b2.metric(t("bt_m_spy"), f"${final_spy:,.2f}", f"{spy_ret:+.2f}%")
                b3.metric(t("bt_m_alpha"), f"{port_ret - spy_ret:+.2f}%")

                fig_bt = go.Figure()
                fig_bt.add_trace(go.Scatter(x=port_curve.index, y=port_curve.values, name=t("bt_curve_port"), line=dict(color="#00E676", width=3)))
                fig_bt.add_trace(go.Scatter(x=spy_curve.index, y=spy_curve.values, name=t("bt_curve_spy"), line=dict(color="#8B949E", width=2, dash="dash")))
                fig_bt.update_layout(template="plotly_dark", height=280, margin=dict(l=10, r=10, t=20, b=10), yaxis_title=t("bt_y_axis"))
                st.plotly_chart(fig_bt, use_container_width=True)
        except Exception as e:
            st.warning(f"{t('bt_err')} {e}")
    else:
        st.info(t("bt_empty"))

# ==================== TAB 5: Leaderboard จัดอันดับ ====================
with tab_rank:
    st.subheader(t("rank_title"))
    st.caption(t("rank_desc"))

    all_users, all_ports = get_all_users_holdings()
    unique_syms = list({p[1] for p in all_ports})
    for sym in unique_syms:
        if sym not in price_cache:
            _, s_inf = fetch_stock(sym, period="5d")
            price_cache[sym] = s_inf["price"] if s_inf else 0.0

    user_port_map = {}
    for u_name, sym, sh, avg_c in all_ports:
        p_now = price_cache.get(sym, avg_c) or avg_c
        user_port_map[u_name] = user_port_map.get(u_name, 0.0) + (sh * p_now)

    rank_rows = []
    for u_name, d_name, u_cash in all_users:
        nw = u_cash + user_port_map.get(u_name, 0.0)
        ret_pct = ((nw - INITIAL_CASH) / INITIAL_CASH) * 100
        rank_rows.append({
            t("investor_col"): f"{d_name} (@{u_name})",
            t("nw_col"): round(nw, 2),
            t("pnl_usd_col"): round(nw - INITIAL_CASH, 2),
            t("ret_pct_col"): round(ret_pct, 2)
        })

    if rank_rows:
        df_rank = pd.DataFrame(rank_rows).sort_values(by=t("ret_pct_col"), ascending=False).reset_index(drop=True)
        df_rank.insert(0, t("rank_col"), [f"🥇 #{i+1}" if i == 0 else f"🥈 #{i+1}" if i == 1 else f"🥉 #{i+1}" if i == 2 else f"#{i+1}" for i in range(len(df_rank))])
        st.dataframe(df_rank, use_container_width=True, hide_index=True)

# ==================== TAB 6: ฉัน (โปรไฟล์ + Badges) ====================
with tab_me:
    st.subheader(t("me_title"))
    tx_count = len(get_transactions(username))

    st.markdown(f"#### {t('ach_title')}")
    badges = [
        (t("b1_t"), t("b1_d"), tx_count >= 1),
        (t("b2_t"), t("b2_d"), len(holdings) >= 3),
        (t("b3_t"), t("b3_d"), total_pnl_pct >= 5.0),
        (t("b4_t"), t("b4_d"), tx_count >= 10),
    ]
    b_cols = st.columns(2)
    for idx, (b_title, b_desc, unlocked) in enumerate(badges):
        with b_cols[idx % 2]:
            status_txt = t("unlocked") if unlocked else t("locked")
            opacity = "1.0" if unlocked else "0.45"
            st.markdown(f"""
            <div class="badge-box" style="opacity:{opacity};">
                <b>{b_title}</b><br>
                <span style="font-size:12px; color:#8B949E;">{b_desc}</span><br>
                <span style="font-size:12px; color:#00E676;">{status_txt}</span>
            </div>
            """, unsafe_allow_html=True)

    st.divider()

    p_col1, p_col2 = st.columns([1.5, 1])
    with p_col1:
        st.markdown('<div class="dime-card">', unsafe_allow_html=True)
        with st.form("profile_form"):
            st.text_input(t("user_locked"), value=profile["username"], disabled=True)
            new_display = st.text_input(t("disp_lbl"), value=profile["display_name"] or "")
            new_email = st.text_input(t("email_lbl"), value=profile["email"] or "")
            st.caption(f"{t('created_lbl')} {profile['created_at']}")
            if st.form_submit_button(t("save_prof"), type="primary"):
                update_profile(username, new_display, new_email)
                st.success(t("prof_saved"))
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    with p_col2:
        st.markdown('<div class="dime-card">', unsafe_allow_html=True)
        st.markdown(f"#### {t('acct_mgmt')}")
        if st.button(t("reset_btn"), use_container_width=True, key="btn_reset_acct"):
            reset_account(username)
            st.success(t("reset_ok"))
            st.rerun()
        st.divider()
        if st.button(t("logout_btn"), type="secondary", use_container_width=True, key="btn_logout"):
            st.session_state.logged_in_user = None
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)