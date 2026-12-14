import streamlit as st
import psycopg2
import hashlib
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Stock! Simulator", page_icon="💸", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0E1117; color: #FAFAFA; }
    div[data-testid="stMetricValue"] { font-size: 25px; color: #00E676; }
    .dime-card {
        background-color: #161B22;
        padding: 18px;
        border-radius: 14px;
        border: 1px solid #30363D;
        margin-bottom: 12px;
    }
    .stock-pill {
        background-color: #1F242D;
        padding: 12px;
        border-radius: 10px;
        border-left: 4px solid #00E676;
        margin-bottom: 6px;
    }
    .badge-box {
        background-color: #1C2331;
        border: 1px solid #2E3A4E;
        border-radius: 10px;
        padding: 10px 14px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

INITIAL_CASH = 3000.0

STOCK_COLLECTIONS = {
    "ยอดนิยม (Popular)": ["AAPL", "NVDA", "TSLA", "MSFT", "GOOGL", "AMZN"],
    "AI & เซมิคอนดักเตอร์": ["NVDA", "AMD", "AVGO", "TSM", "MSFT", "PLTR"],
    "แบรนด์ใกล้ตัว (Consumer)": ["AAPL", "KO", "MCD", "SBUX", "NKE", "DIS"],
    "กองทุนดัชนี (ETFs)": ["SPY", "QQQ", "VOO", "VTI", "SCHD", "SOXX"]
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
        return True, "สร้างบัญชีสำเร็จ! คุณได้รับเงินตั้งต้น $3,000.00"
    except psycopg2.IntegrityError:
        conn.rollback()
        return False, "Username นี้มีผู้ใช้งานแล้ว กรุณาใช้ชื่ออื่น"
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
    df = pd.read_sql_query(
        'SELECT timestamp AS "วัน-เวลา", action AS "ประเภท", symbol AS "หุ้น", price AS "ราคา ($)", shares AS "จำนวนหุ้น", total_usd AS "ยอดรวม ($)" FROM transactions WHERE username = %s ORDER BY id DESC',
        conn, params=(username,)
    )
    conn.close()
    return df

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
            return False, "ยอดเงินสดไม่เพียงพอ"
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
            return False, "จำนวนหุ้นไม่เพียงพอสำหรับการขาย"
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
    return True, f"ทำรายการ {action} หุ้น {symbol} สำเร็จ!"

try:
    init_db()
except Exception as e:
    st.error(f"เชื่อมต่อฐานข้อมูล Neon ไม่สำเร็จ: {e}")
    st.info("กรุณาตรวจสอบไฟล์ .streamlit/secrets.toml ว่ามีค่า DATABASE_URL ถูกต้องและติดตั้ง psycopg2-binary แล้ว")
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
        st.markdown("<h1 style='text-align: center; color: #00E676;'>💸 Stock! Simulator</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #8B949E;'>จำลองการลงทุนหุ้นสหรัฐฯ รับเงินทดลอง $3,000 ทันทีเมื่อสมัครสมาชิก</p>", unsafe_allow_html=True)

        auth_tab1, auth_tab2 = st.tabs([" เข้าสู่ระบบ (Login)", " สร้างบัญชีใหม่ (Register)"])

        with auth_tab1:
            with st.form("login_form"):
                l_user = st.text_input("Username").strip()
                l_pass = st.text_input("Password", type="password")
                if st.form_submit_button("เข้าสู่ระบบ", type="primary", use_container_width=True):
                    if authenticate_user(l_user, l_pass):
                        st.session_state.logged_in_user = l_user
                        st.rerun()
                    else:
                        st.error("Username หรือ Password ไม่ถูกต้อง")

        with auth_tab2:
            with st.form("register_form"):
                r_user = st.text_input("ตั้งชื่อ Username (ภาษาอังกฤษ/ตัวเลข)").strip()
                r_name = st.text_input("ชื่อที่แสดงในโปรไฟล์ (Display Name)").strip()
                r_email = st.text_input("อีเมล (ไม่บังคับ)").strip()
                r_pass = st.text_input("ตั้งรหัสผ่าน (Password)", type="password")
                r_pass2 = st.text_input("ยืนยันรหัสผ่านอีกครั้ง", type="password")
                if st.form_submit_button("สร้างบัญชีและรับ $3,000", type="primary", use_container_width=True):
                    if not r_user or not r_pass:
                        st.warning("กรุณากรอก Username และ Password")
                    elif r_pass != r_pass2:
                        st.error("รหัสผ่านทั้งสองช่องไม่ตรงกัน")
                    else:
                        ok, msg = register_user(r_user, r_pass, r_name or r_user, r_email)
                        if ok:
                            st.success(msg + " สามารถเข้าสู่ระบบได้ทันที")
                        else:
                            st.error(msg)
    st.stop()

# ==================== 4. หน้าหลักหลัง Login สำเร็จ ====================
username = st.session_state.logged_in_user
profile = get_user_profile(username)
holdings = get_portfolio(username)
watchlist = get_watchlist(username)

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
        "หุ้น": item["symbol"],
        "จำนวนหุ้น": round(item["shares"], 6),
        "ต้นทุนเฉลี่ย ($)": round(item["avg_cost"], 2),
        "ราคาปัจจุบัน ($)": round(cur_p, 2),
        "มูลค่ารวม ($)": round(m_val, 2),
        "กำไร/ขาดทุน ($)": round(pnl, 2),
        "กำไร/ขาดทุน (%)": round(pnl_pct, 2)
    })

net_worth = profile["cash"] + port_value
total_pnl = net_worth - INITIAL_CASH
total_pnl_pct = (total_pnl / INITIAL_CASH) * 100

top_col1, top_col2 = st.columns([3, 1.2])
with top_col1:
    st.markdown(f"###  สวัสดี, **{profile['display_name']}** (`@{username}`)")
with top_col2:
    st.markdown(
        f"<div style='text-align:right; padding-top:6px;'>"
        f"พอร์ตรวม: <b style='color:#00E676; font-size:18px;'>${net_worth:,.2f}</b> ({total_pnl_pct:+.2f}%)<br>"
        f"<span style='font-size:13px; color:#8B949E;'>เงินสดพร้อมใช้: ${profile['cash']:,.2f}</span>"
        f"</div>",
        unsafe_allow_html=True
    )

tab_explore, tab_assets, tab_history, tab_backtest, tab_rank, tab_me = st.tabs([
    "สำรวจ & ซื้อขาย",
    "สินทรัพย์ของฉัน",
    "รายการซื้อขาย",
    "Backtest กลยุทธ์",
    "จัดอันดับ (Leaderboard)",
    "ฉัน (โปรไฟล์)"
])

# ==================== TAB 1: สำรวจ & ซื้อขาย ====================
with tab_explore:
    if watchlist:
        st.markdown("#####  รายการโปรดของฉัน (Watchlist)")
        w_cols = st.columns(min(len(watchlist), 6))
        for i, w_sym in enumerate(watchlist[:6]):
            _, w_info = fetch_stock(w_sym, period="5d")
            with w_cols[i]:
                if w_info:
                    w_col = "#00E676" if w_info["change"] >= 0 else "#FF5252"
                    st.markdown(f"**{w_sym}** `${w_info['price']:,.2f}` <span style='color:{w_col}; font-size:12px;'>({w_info['pct_change']:+.2f}%)</span>", unsafe_allow_html=True)
                if st.button("ดูกราฟ", key=f"wl_{w_sym}", use_container_width=True):
                    st.session_state.selected_ticker = w_sym

    st.divider()

    selected_cat = st.segmented_control(
        "หมวดหมู่หุ้นแนะนำ",
        options=list(STOCK_COLLECTIONS.keys()),
        default=list(STOCK_COLLECTIONS.keys())[0]
    ) if hasattr(st, "segmented_control") else st.selectbox("เลือกหมวดหมู่หุ้นแนะนำ", list(STOCK_COLLECTIONS.keys()))

    rec_tickers = STOCK_COLLECTIONS[selected_cat]
    rec_cols = st.columns(len(rec_tickers))
    for idx, sym in enumerate(rec_tickers):
        _, r_info = fetch_stock(sym, period="5d")
        with rec_cols[idx]:
            if r_info:
                color = "#00E676" if r_info["change"] >= 0 else "#FF5252"
                st.markdown(f"""
                <div class="stock-pill" style="border-left-color: {color};">
                    <b>{sym}</b><br>
                    <span style="font-size:16px;">${r_info['price']:,.2f}</span><br>
                    <span style="color:{color}; font-size:12px;">{r_info['pct_change']:+.2f}%</span>
                </div>
                """, unsafe_allow_html=True)
            if st.button(f"เลือก {sym}", key=f"cat_{sym}", use_container_width=True):
                st.session_state.selected_ticker = sym

    st.divider()

    c_search, c_period = st.columns([3, 1])
    with c_search:
        search_input = st.text_input(" ค้นหาชื่อย่อหุ้นสหรัฐฯ (เช่น AAPL, NVDA, META, KO, SPY)", value=st.session_state.selected_ticker).upper().strip()
        if search_input:
            st.session_state.selected_ticker = search_input
    with c_period:
        period = st.selectbox("ช่วงเวลากราฟ", ["5d", "1mo", "3mo", "6mo", "1y", "5y"], index=1)

    hist, info = fetch_stock(st.session_state.selected_ticker, period=period)

    col_chart, col_order = st.columns([2, 1])

    with col_chart:
        if hist is not None and info is not None:
            head_c1, head_c2 = st.columns([3, 1])
            with head_c1:
                st.markdown(f"### {info['name']} (`{info['symbol']}`)")
            with head_c2:
                is_fav = info["symbol"] in watchlist
                fav_label = " ลบจากโปรด" if is_fav else " เพิ่มรายการโปรด"
                if st.button(fav_label, use_container_width=True):
                    toggle_watchlist(username, info["symbol"])
                    st.rerun()

            m1, m2, m3 = st.columns(3)
            m1.metric("ราคาล่าสุด (USD)", f"${info['price']:,.2f}", f"{info['change']:+.2f} ({info['pct_change']:+.2f}%)")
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
                height=340,
                margin=dict(l=10, r=10, t=15, b=10),
                yaxis=dict(range=[y_min, y_max], title="USD ($)"),
                xaxis=dict(title="")
            )
            st.plotly_chart(fig)
        else:
            st.error(f"ไม่พบข้อมูลหุ้น '{st.session_state.selected_ticker}' กรุณาลองค้นหาด้วยรหัสหุ้นอื่น")

    with col_order:
        st.markdown('<div class="dime-card">', unsafe_allow_html=True)
        st.subheader(" ซื้อ / ขายหุ้น")

        if hist is not None and info is not None:
            cur_price = float(info["price"])
            cash_now = float(profile["cash"])
            cur_pos = next((x for x in holdings if x["symbol"] == info["symbol"]), None)
            owned_sh = float(cur_pos["shares"]) if cur_pos else 0.0
            owned_usd = owned_sh * cur_price

            st.caption(f"หุ้นที่เลือก: **{info['symbol']}** @ **${cur_price:,.2f}**")
            st.caption(f" เงินสดคงเหลือ: **${cash_now:,.2f}** |  ถืออยู่: **{owned_sh:.6f}** หุ้น")

            side = st.radio("ประเภทคำสั่ง", ["ซื้อ (Buy)", "ขาย (Sell)"], horizontal=True, key="trade_side")

            if side == "ซื้อ (Buy)":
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
                        "จำนวนเงินที่ต้องการซื้อ ($ USD)",
                        min_value=1.0,
                        max_value=cash_now,
                        step=10.0,
                        key="buy_usd_input"
                    )
                    est_shares = usd_amount / cur_price
                    rem_cash_after = cash_now - usd_amount

                    st.markdown(
                        f"**สรุปคำสั่งซื้อ:** ได้รับประมาณ **{est_shares:.6f}** หุ้น<br>"
                        f"<span style='font-size:13px; color:#8B949E;'>เงินสดคงเหลือหลังซื้อ: ${rem_cash_after:,.2f}</span>",
                        unsafe_allow_html=True
                    )

                    if st.button(" ยืนยันคำสั่งซื้อ", type="primary", use_container_width=True, key="btn_confirm_buy"):
                        ok, msg = execute_trade(username, "BUY", info["symbol"], cur_price, est_shares, usd_amount)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                else:
                    st.warning("เงินสดคงเหลือไม่ถึง $1.00")

            else:
                if owned_sh > 0:
                    sell_type = st.selectbox(
                        "เลือกรูปแบบการขาย",
                        ["ระบุจำนวนเงิน ($)", "ขาย 25%", "ขายครึ่งหนึ่ง (50%)", "ขายทั้งหมด (100%)"],
                        key="sell_type_select"
                    )
                    if sell_type == "ระบุจำนวนเงิน ($)":
                        sell_usd = st.number_input(
                            "จำนวนเงินที่ต้องการขาย ($ USD)",
                            min_value=0.01,
                            max_value=max(0.01, owned_usd),
                            value=max(0.01, owned_usd),
                            step=10.0,
                            key="sell_usd_input"
                        )
                        sell_sh = sell_usd / cur_price
                    elif sell_type == "ขาย 25%":
                        sell_usd = owned_usd * 0.25
                        sell_sh = owned_sh * 0.25
                    elif sell_type == "ขายครึ่งหนึ่ง (50%)":
                        sell_usd = owned_usd * 0.5
                        sell_sh = owned_sh * 0.5
                    else:
                        sell_usd = owned_usd
                        sell_sh = owned_sh

                    st.markdown(
                        f"**สรุปคำสั่งขาย:** ขาย **{sell_sh:.6f}** หุ้น (~**${sell_usd:,.2f}**)<br>"
                        f"<span style='font-size:13px; color:#8B949E;'>เงินสดที่จะได้รับเพิ่ม: +${sell_usd:,.2f}</span>",
                        unsafe_allow_html=True
                    )

                    if st.button(" ยืนยันคำสั่งขาย", type="primary", use_container_width=True, key="btn_confirm_sell"):
                        ok, msg = execute_trade(username, "SELL", info["symbol"], cur_price, sell_sh, sell_usd)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                else:
                    st.warning(f"คุณยังไม่มีหุ้น {info['symbol']} ในพอร์ต")
        else:
            st.info("กรุณาเลือกหรือค้นหาหุ้นที่มีข้อมูลราคาเพื่อส่งคำสั่งซื้อ-ขาย")

        st.markdown('</div>', unsafe_allow_html=True)

# ==================== TAB 2: สินทรัพย์ของฉัน ====================
with tab_assets:
    st.subheader("ภาพรวมสินทรัพย์ทั้งหมด")
    m1, m2, m3 = st.columns(3)
    m1.metric("มูลค่าพอร์ตรวม (Net Worth)", f"${net_worth:,.2f}", f"{total_pnl:+.2f} ({total_pnl_pct:+.2f}%)")
    m2.metric("เงินสดคงเหลือ (Cash)", f"${profile['cash']:,.2f}")
    m3.metric("มูลค่าหุ้นที่ถือครอง (Stocks)", f"${port_value:,.2f}")

    st.divider()
    if port_details:
        df_assets = pd.DataFrame(port_details)
        a_col1, a_col2 = st.columns([2, 1])
        with a_col1:
            st.markdown("#### รายการหุ้นในพอร์ต")
            st.dataframe(df_assets, use_container_width=True, hide_index=True)
        with a_col2:
            st.markdown("#### สัดส่วนสินทรัพย์")
            pie_data = pd.DataFrame(
                [{"สินทรัพย์": "เงินสด (USD)", "มูลค่า": profile["cash"]}]
                + [{"สินทรัพย์": r["หุ้น"], "มูลค่า": r["มูลค่ารวม ($)"]} for r in port_details]
            )
            fig_pie = px.pie(pie_data, values="มูลค่า", names="สินทรัพย์", hole=0.45)
            fig_pie.update_layout(template="plotly_dark", height=300, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_pie)
    else:
        st.info("ตอนนี้คุณถือครองเฉพาะเงินสด ยังไม่มีหุ้นในพอร์ต")

# ==================== TAB 3: รายการซื้อขาย ====================
with tab_history:
    st.subheader("ประวัติคำสั่งซื้อ-ขายทั้งหมด")
    df_tx = get_transactions(username)
    if not df_tx.empty:
        st.dataframe(df_tx, use_container_width=True, hide_index=True)
    else:
        st.info("ยังไม่มีประวัติรายการซื้อขาย")

# ==================== TAB 4: Backtest กลยุทธ์ย้อนหลัง ====================
with tab_backtest:
    st.subheader(" ทดสอบจัดสรรพอร์ตย้อนหลัง (Portfolio Backtesting)")
    st.caption("จำลองว่าหากนำเงิน $3,000 มาแบ่งสัดส่วนลงทุนเท่าๆ กันในหุ้นที่เลือกย้อนหลัง ผลตอบแทนจะเป็นอย่างไรเมื่อเทียบกับตลาด (SPY)")

    bt_tickers = st.multiselect(
        "เลือกหุ้นที่ต้องการจัดพอร์ตจำลอง (เลือกได้ 1-6 ตัว)",
        options=["AAPL", "NVDA", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "KO", "QQQ"],
        default=["AAPL", "NVDA", "MSFT"]
    )
    bt_period = st.selectbox("ระยะเวลาย้อนหลัง", ["6mo", "1y", "2y", "5y"], index=1)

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
                b1.metric("มูลค่าพอร์ตจำลองของคุณ", f"${final_port:,.2f}", f"{port_ret:+.2f}%")
                b2.metric("มูลค่าหากลงทุน S&P 500 (SPY)", f"${final_spy:,.2f}", f"{spy_ret:+.2f}%")
                b3.metric("ชนะ/แพ้ตลาด (Alpha)", f"{port_ret - spy_ret:+.2f}%")

                fig_bt = go.Figure()
                fig_bt.add_trace(go.Scatter(x=port_curve.index, y=port_curve.values, name="พอร์ตจำลองของคุณ", line=dict(color="#00E676", width=3)))
                fig_bt.add_trace(go.Scatter(x=spy_curve.index, y=spy_curve.values, name="เกณฑ์มาตรฐาน SPY", line=dict(color="#8B949E", width=2, dash="dash")))
                fig_bt.update_layout(template="plotly_dark", height=350, margin=dict(l=10, r=10, t=20, b=10), yaxis_title="มูลค่าพอร์ต ($ USD)")
                st.plotly_chart(fig_bt)
        except Exception as e:
            st.warning(f"ไม่สามารถดึงข้อมูลย้อนหลังได้ในขณะนี้: {e}")
    else:
        st.info("กรุณาเลือกหุ้นอย่างน้อย 1 ตัวเพื่อเริ่มทดสอบ Backtest")

# ==================== TAB 5: Leaderboard จัดอันดับ ====================
with tab_rank:
    st.subheader("กระดานจัดอันดับนักลงทุน (Leaderboard)")
    st.caption("จัดอันดับจากผลตอบแทนรวม (%) เทียบกับเงินตั้งต้น $3,000 ของผู้ใช้งานทั้งหมดในระบบ")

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
            "นักลงทุน": f"{d_name} (@{u_name})",
            "มูลค่าพอร์ตรวม ($)": round(nw, 2),
            "กำไร/ขาดทุน ($)": round(nw - INITIAL_CASH, 2),
            "ผลตอบแทน (%)": round(ret_pct, 2)
        })

    if rank_rows:
        df_rank = pd.DataFrame(rank_rows).sort_values(by="ผลตอบแทน (%)", ascending=False).reset_index(drop=True)
        df_rank.insert(0, "อันดับ", [f"🥇 #{i+1}" if i == 0 else f"🥈 #{i+1}" if i == 1 else f"🥉 #{i+1}" if i == 2 else f"#{i+1}" for i in range(len(df_rank))])
        st.dataframe(df_rank, use_container_width=True, hide_index=True)

# ==================== TAB 6: ฉัน (โปรไฟล์ + Badges) ====================
with tab_me:
    st.subheader("ข้อมูลบัญชีและเหรียญตราความสำเร็จ")
    tx_count = len(get_transactions(username))

    st.markdown("#### 🎖️ ความสำเร็จของฉัน (Achievements)")
    badges = [
        ("🚀 ก้าวแรกสู่ตลาด", "ทำรายการซื้อขายครั้งแรก", tx_count >= 1),
        ("🧺 กระจายความเสี่ยง", "ถือหุ้นพร้อมกันอย่างน้อย 3 ตัว", len(holdings) >= 3),
        ("📈 พอร์ตเขียวสดใส", "ทำกำไรรวมมากกว่า +5%", total_pnl_pct >= 5.0),
        ("💎 เทรดเดอร์สายลุย", "ทำรายการซื้อขายครบ 10 ครั้ง", tx_count >= 10),
    ]
    b_cols = st.columns(4)
    for idx, (b_title, b_desc, unlocked) in enumerate(badges):
        with b_cols[idx]:
            status_txt = "✅ ปลดล็อกแล้ว" if unlocked else "🔒 ยังไม่ปลดล็อก"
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
            st.text_input("Username (ไม่สามารถแก้ไขได้)", value=profile["username"], disabled=True)
            new_display = st.text_input("ชื่อที่แสดง (Display Name)", value=profile["display_name"] or "")
            new_email = st.text_input("อีเมล", value=profile["email"] or "")
            st.caption(f"วันที่สร้างบัญชี: {profile['created_at']}")
            if st.form_submit_button(" บันทึกการแก้ไขโปรไฟล์", type="primary"):
                update_profile(username, new_display, new_email)
                st.success("อัปเดตข้อมูลโปรไฟล์เรียบร้อยแล้ว!")
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    with p_col2:
        st.markdown('<div class="dime-card">', unsafe_allow_html=True)
        st.markdown("#### การจัดการบัญชี")
        if st.button("🔄 รีเซ็ตพอร์ตกลับเป็น $3,000", use_container_width=True):
            reset_account(username)
            st.success("รีเซ็ตเงินสดเป็น $3,000.00 และล้างประวัติเรียบร้อย")
            st.rerun()
        st.divider()
        if st.button("🚪 ออกจากระบบ (Logout)", type="secondary", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)