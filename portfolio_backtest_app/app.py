from datetime import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_loader import ASSET_CATALOG, PRESETS, load_and_align_data
from optimizer import (
    calculate_backtest_stats,
    get_portfolio_metrics,
    optimize_portfolio,
    simulate_efficient_frontier,
)

# ==========================================
# 1. ตั้งค่าหน้าเว็บ & สไตล์ UI (Jitta Wealth Mint Theme)
# ==========================================
st.set_page_config(
    page_title="QuantPort | จัดสรรพอร์ตการลงทุนอัจฉริยะ",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Prompt', sans-serif !important;
    }

    /* พื้นหลังหลักและแถบด้านข้าง */
    .stApp {
        background-color: #F8FAFC;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }

    /* ปรับแต่งการ์ดตัวเลข (Metrics) สไตล์มินิมอล */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #00B894;
        padding: 16px 20px;
        border-radius: 14px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.03);
    }

    /* ปุ่ม Quick Presets */
    div.stButton > button {
        border-radius: 10px;
        border: 1px solid #CBD5E1;
        background-color: #FFFFFF;
        color: #1E293B;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover {
        border-color: #00B894;
        background-color: #E6F8F3;
        color: #008F72;
    }

    /* แถบเมนูนำทาง (Tabs) */
    div[data-testid="stTabs"] button {
        font-size: 15px;
        font-weight: 600;
        color: #475569;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: #00B894 !important;
        border-bottom-color: #00B894 !important;
    }

    /* Hero Banner ด้านบน */
    .hero-banner {
        background: linear-gradient(120deg, #E6F8F3 0%, #FFFFFF 65%, #F0FDF4 100%);
        border: 1px solid #B2EBF2;
        border-radius: 18px;
        padding: 24px 30px;
        margin-bottom: 20px;
        box-shadow: 0 4px 15px rgba(0, 184, 148, 0.06);
    }
    .hero-title {
        color: #0F172A;
        font-size: 26px;
        font-weight: 700;
        margin-bottom: 6px;
    }
    .hero-highlight {
        color: #00B894;
    }
    .hero-subtitle {
        color: #475569;
        font-size: 15px;
        margin: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "selected_assets" not in st.session_state:
    st.session_state.selected_assets = PRESETS["balanced"]

# ==========================================
# 2. แถบเมนูด้านข้าง (Sidebar Inputs)
# ==========================================
st.sidebar.markdown("## 🌱 **QuantPort**")
st.sidebar.caption("ตั้งค่าพารามิเตอร์การจัดสรรพอร์ตของคุณ")

st.sidebar.markdown("**⚡ เลือกสูตรพอร์ตแนะนำ (Quick Presets)**")
p_col1, p_col2, p_col3 = st.sidebar.columns(3)
if p_col1.button("⚖️ สมดุล", width="stretch"):
    st.session_state.selected_assets = PRESETS["balanced"]
if p_col2.button("🚀 7 นางฟ้า", width="stretch"):
    st.session_state.selected_assets = PRESETS["tech"]
if p_col3.button("🛡️ ปลอดภัย", width="stretch"):
    st.session_state.selected_assets = PRESETS["defensive"]

selected_labels = st.sidebar.multiselect(
    "1. เลือกสินทรัพย์เข้าพอร์ต (อย่างน้อย 2 ตัว)",
    options=list(ASSET_CATALOG.keys()),
    key="selected_assets",
)
tickers = [ASSET_CATALOG[label] for label in selected_labels]

st.sidebar.divider()

strategy_mode = st.sidebar.radio(
    "2. เป้าหมายการลงทุน (Strategy)",
    options=[
        "Max Sharpe Ratio (เน้นผลตอบแทนคุ้มเสี่ยง)",
        "Minimum Volatility (เน้นมั่นคง ผันผวนต่ำ)",
    ],
    index=0,
)

initial_budget = st.sidebar.number_input(
    "3. งบประมาณเริ่มต้น (บาท)",
    min_value=10000,
    max_value=50000000,
    value=250000,
    step=10000,
)

col_d1, col_d2 = st.sidebar.columns(2)
start_date = col_d1.date_input("วันเริ่มต้นข้อมูล", datetime(2020, 1, 1))
end_date = col_d2.date_input("วันสิ้นสุดข้อมูล", datetime(2026, 1, 1))

train_ratio = st.sidebar.slider(
    "4. สัดส่วนชุดฝึกสอน (Train Set %)", min_value=50, max_value=90, value=70, step=5
)

col_w1, col_w2 = st.sidebar.columns(2)
min_weight = col_w1.slider("ขั้นต่ำต่อตัว (%)", 0, 15, 5, 1) / 100.0
max_weight = col_w2.slider("สูงสุดต่อตัว (%)", 20, 100, 45, 5) / 100.0
risk_free_rate = 0.04

# ==========================================
# 3. Hero Banner & ประมวลผลโมเดล
# ==========================================
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-title">
            ลงทุนอย่างมั่นใจด้วยเทคโนโลยี <span class="hero-highlight">QuantPort</span>
        </div>
        <p class="hero-subtitle">
            ระบบจำลองการจัดสรรพอร์ตการลงทุนอัตโนมัติ (หุ้นสหรัฐฯ 7 นางฟ้า, ETF อุตสาหกรรม/การแพทย์ และทองคำ) พร้อมทดสอบกลยุทธ์ย้อนหลัง
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

if len(tickers) < 2:
    st.warning("⚠️ กรุณาเลือกสินทรัพย์อย่างน้อย 2 ตัวในแถบด้านซ้าย หรือกดปุ่มสูตรพอร์ตแนะนำ")
    st.stop()

with st.spinner("กำลังดึงข้อมูลตลาดและคำนวณสัดส่วนพอร์ตที่เหมาะสมที่สุด..."):
    df_prices = load_and_align_data(tickers, start_date, end_date)

if df_prices.empty or len(df_prices) < 50:
    st.error("❌ ข้อมูลในช่วงเวลาที่เลือกไม่เพียงพอ กรุณาขยายช่วงเวลาให้กว้างขึ้น")
    st.stop()

returns = np.log(df_prices / df_prices.shift(1)).dropna()
split_idx = int(len(returns) * (train_ratio / 100.0))
train_returns = returns.iloc[:split_idx]
test_prices = df_prices.iloc[split_idx:]

opt_weights, train_mean_ret, train_cov_mat = optimize_portfolio(
    train_returns, min_weight, max_weight, strategy_mode, risk_free_rate
)
equal_weights = np.array([1.0 / len(df_prices.columns)] * len(df_prices.columns))
short_title = "Max Sharpe Ratio" if "Max Sharpe" in strategy_mode else "Min Volatility"

test_simple_returns = test_prices.pct_change().dropna()
port_opt_daily = test_simple_returns.dot(opt_weights)
port_eq_daily = test_simple_returns.dot(equal_weights)

cum_opt_value = initial_budget * (1 + port_opt_daily).cumprod()
cum_eq_value = initial_budget * (1 + port_eq_daily).cumprod()

opt_tot_ret, opt_vol, opt_sharpe, opt_mdd, opt_dd_series = calculate_backtest_stats(
    port_opt_daily, cum_opt_value, initial_budget, risk_free_rate
)
eq_tot_ret, eq_vol, eq_sharpe, eq_mdd, eq_dd_series = calculate_backtest_stats(
    port_eq_daily, cum_eq_value, initial_budget, risk_free_rate
)

st.caption(
    f"🗓️ **ข้อมูลทั้งหมด:** {len(returns)} วันทำการ  |  "
    f"**Train Set ({train_ratio}%):** {returns.index[0].strftime('%d/%m/%Y')} – {returns.index[split_idx-1].strftime('%d/%m/%Y')}  |  "
    f"**Test Set ({100-train_ratio}%):** {returns.index[split_idx].strftime('%d/%m/%Y')} – {returns.index[-1].strftime('%d/%m/%Y')}"
)

# โทนสีกราฟสไตล์ Jitta Mint & Pastel
MINT_PALETTE = ["#00B894", "#0984E3", "#FDCB6E", "#FF7675", "#6C5CE7", "#55EFC4", "#74B9FF"]

# ==========================================
# 4. ระบบสลับหน้าจอ 4 หน้า (Navigation Tabs)
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 จัดสรรพอร์ต & ผลย้อนหลัง",
    "🎯 เส้นพรมแดนพอร์ต (Efficient Frontier)",
    "🔍 วิเคราะห์รายสินทรัพย์",
    "📖 คู่มือ & ทฤษฎี",
])

with tab1:
    st.subheader(f"1. สัดส่วนพอร์ตที่เหมาะสมที่สุด ({short_title})")
    alloc_df = pd.DataFrame({
        "สินทรัพย์ (Ticker)": df_prices.columns,
        "สัดส่วนน้ำหนัก (%)": np.round(opt_weights * 100, 2),
        "จำนวนเงินลงทุน (บาท)": np.round(opt_weights * initial_budget, 2),
    }).sort_values(by="สัดส่วนน้ำหนัก (%)", ascending=False)

    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.dataframe(
            alloc_df,
            width="stretch",
            hide_index=True,
            column_config={
                "สัดส่วนน้ำหนัก (%)": st.column_config.ProgressColumn(
                    "สัดส่วนน้ำหนัก (%)", format="%.2f%%", min_value=0, max_value=100
                ),
                "จำนวนเงินลงทุน (บาท)": st.column_config.NumberColumn(
                    "จำนวนเงินลงทุน (บาท)", format="฿%,.2f"
                ),
            },
        )
        st.download_button(
            label="📥 ดาวน์โหลดสัดส่วนพอร์ต (CSV)",
            data=alloc_df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"quantport_{short_title.replace(' ', '_')}.csv",
            mime="text/csv",
        )

    with c2:
        fig_pie = px.pie(
            alloc_df[alloc_df["สัดส่วนน้ำหนัก (%)"] > 0],
            values="สัดส่วนน้ำหนัก (%)",
            names="สินทรัพย์ (Ticker)",
            hole=0.52,
            color_discrete_sequence=MINT_PALETTE,
        )
        fig_pie.update_traces(textposition="outside", textinfo="percent+label")
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=20, b=20, l=20, r=20),
            height=330,
            showlegend=False,
        )
        st.plotly_chart(fig_pie, width="stretch")

    st.divider()
    st.subheader("2. ผลลัพธ์การทดสอบย้อนหลัง (Out-of-Sample Backtesting)")

    diff_ret = opt_tot_ret - eq_tot_ret
    if diff_ret >= 0:
        st.success(
            f"✅ **ผลการทดสอบ:** พอร์ต **{short_title}** สร้างผลตอบแทนสะสมชนะการแบ่งลงทุนเท่ากันอยู่ **+{diff_ret:.2f}%** "
            f"(กำไรส่วนต่าง **+{(cum_opt_value.iloc[-1] - cum_eq_value.iloc[-1]):,.2f} บาท**)"
        )
    else:
        st.info(
            f"🛡️ **ผลการทดสอบ:** พอร์ต **{short_title}** เน้นเสถียรภาพ โดยมีจุดขาดทุนสูงสุด (Max Drawdown) ที่ **{opt_mdd:.2f}%** "
            f"เทียบกับพอร์ตแบ่งเท่ากันที่ **{eq_mdd:.2f}%**"
        )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("มูลค่าพอร์ตสุดท้าย", f"฿{cum_opt_value.iloc[-1]:,.0f}", f"{opt_tot_ret:+.2f}%")
    m2.metric("Sharpe Ratio", f"{opt_sharpe:.2f}", f"{opt_sharpe - eq_sharpe:+.2f} vs ตลาด")
    m3.metric("ความผันผวนต่อปี", f"{opt_vol:.2f}%", f"{opt_vol - eq_vol:+.2f}%", delta_color="inverse")
    m4.metric("ขาดทุนสูงสุด (Max DD)", f"{opt_mdd:.2f}%", f"{opt_mdd - eq_mdd:+.2f}%")

    fig_bt = go.Figure()
    fig_bt.add_trace(
        go.Scatter(
            x=cum_opt_value.index,
            y=cum_opt_value,
            mode="lines",
            name=f"Optimized ({short_title})",
            line=dict(color="#00B894", width=3.5),
            fill="tozeroy",
            fillcolor="rgba(0, 184, 148, 0.08)",
        )
    )
    fig_bt.add_trace(
        go.Scatter(
            x=cum_eq_value.index,
            y=cum_eq_value,
            mode="lines",
            name="Equal-Weighted (Benchmark)",
            line=dict(color="#94A3B8", width=2, dash="dash"),
        )
    )
    fig_bt.update_layout(
        title="การเติบโตของมูลค่าพอร์ตสะสม (บาท)",
        xaxis_title="วันที่",
        yaxis_title="มูลค่าพอร์ต (บาท)",
        hovermode="x unified",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=400,
    )
    fig_bt.update_xaxes(showgrid=True, gridcolor="#F1F5F9")
    fig_bt.update_yaxes(showgrid=True, gridcolor="#F1F5F9")
    st.plotly_chart(fig_bt, width="stretch")

    with st.expander("📉 ดูกราฟช่วงปรับตัวลง (Drawdown) และตารางเปรียบเทียบตัวชี้วัด"):
        fig_dd = go.Figure()
        fig_dd.add_trace(
            go.Scatter(
                x=opt_dd_series.index,
                y=opt_dd_series,
                fill="tozeroy",
                name=f"Optimized ({short_title})",
                line=dict(color="#FF7675"),
                fillcolor="rgba(255, 118, 117, 0.15)",
            )
        )
        fig_dd.add_trace(
            go.Scatter(
                x=eq_dd_series.index,
                y=eq_dd_series,
                name="Equal-Weighted",
                line=dict(color="#94A3B8", dash="dot"),
            )
        )
        fig_dd.update_layout(
            title="เปอร์เซ็นต์การปรับตัวลงจากจุดสูงสุด (Drawdown %)",
            yaxis_title="Drawdown (%)",
            hovermode="x unified",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=300,
        )
        st.plotly_chart(fig_dd, width="stretch")

        comp_df = pd.DataFrame({
            "ตัวชี้วัด (Metrics)": ["ผลตอบแทนสะสม", "มูลค่าพอร์ตสุดท้าย", "ความผันผวนต่อปี", "Sharpe Ratio", "จุดขาดทุนสูงสุด (Max DD)"],
            f"Optimized ({short_title})": [f"{opt_tot_ret:.2f}%", f"{cum_opt_value.iloc[-1]:,.2f} บาท", f"{opt_vol:.2f}%", f"{opt_sharpe:.4f}", f"{opt_mdd:.2f}%"],
            "Equal-Weighted (แบ่งเท่ากัน)": [f"{eq_tot_ret:.2f}%", f"{cum_eq_value.iloc[-1]:,.2f} บาท", f"{eq_vol:.2f}%", f"{eq_sharpe:.4f}", f"{eq_mdd:.2f}%"],
        })
        st.table(comp_df)

with tab2:
    st.subheader("🎯 เส้นพรมแดนที่มีประสิทธิภาพ (Monte Carlo Efficient Frontier)")
    sim_vols, sim_rets, sim_sharpes = simulate_efficient_frontier(
        train_mean_ret, train_cov_mat, len(df_prices.columns), 1500, risk_free_rate
    )
    opt_r, opt_v, _ = get_portfolio_metrics(opt_weights, train_mean_ret, train_cov_mat, risk_free_rate)
    eq_r, eq_v, _ = get_portfolio_metrics(equal_weights, train_mean_ret, train_cov_mat, risk_free_rate)

    fig_ef = go.Figure()
    fig_ef.add_trace(
        go.Scatter(
            x=sim_vols,
            y=sim_rets,
            mode="markers",
            name="พอร์ตจำลอง 1,500 รูปแบบ",
            marker=dict(
                size=6,
                color=sim_sharpes,
                colorscale="Tealgrn",
                showscale=True,
                colorbar=dict(title="Sharpe Ratio"),
                opacity=0.7,
            ),
        )
    )
    fig_ef.add_trace(
        go.Scatter(
            x=[opt_v * 100],
            y=[opt_r * 100],
            mode="markers+text",
            name=f"พอร์ตของคุณ ({short_title})",
            text=[f"★ {short_title}"],
            textposition="top center",
            marker=dict(size=18, color="#FF7675", symbol="star"),
        )
    )
    fig_ef.add_trace(
        go.Scatter(
            x=[eq_v * 100],
            y=[eq_r * 100],
            mode="markers+text",
            name="Equal-Weighted",
            text=["Equal-Weight"],
            textposition="bottom center",
            marker=dict(size=13, color="#FDCB6E", symbol="diamond"),
        )
    )
    fig_ef.update_layout(
        title="ความสัมพันธ์ระหว่างความเสี่ยงและผลตอบแทนคาดหวัง",
        xaxis_title="ความผันผวนต่อปี (Annual Volatility %)",
        yaxis_title="ผลตอบแทนคาดหวังต่อปี (Expected Return %)",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=480,
    )
    st.plotly_chart(fig_ef, width="stretch")

with tab3:
    st.subheader("🔍 วิเคราะห์ความเคลื่อนไหวและค่าสหสัมพันธ์รายสินทรัพย์")
    norm_prices = (df_prices / df_prices.iloc[0]) * 100
    fig_norm = px.line(
        norm_prices,
        title="เปรียบเทียบการเติบโตของราคาสินทรัพย์รายตัว (ปรับฐานเริ่มต้น = 100)",
        color_discrete_sequence=MINT_PALETTE,
    )
    fig_norm.update_layout(height=380, hovermode="x unified", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
    st.plotly_chart(fig_norm, width="stretch")

    col_a1, col_a2 = st.columns([1.1, 1])
    with col_a1:
        st.markdown("**ตารางค่าสหสัมพันธ์ (Correlation Matrix)**")
        fig_corr = px.imshow(
            returns.corr(),
            text_auto=".2f",
            color_continuous_scale="Teal",
            zmin=-1,
            zmax=1,
            aspect="auto",
        )
        fig_corr.update_layout(height=360, paper_bgcolor="#FFFFFF")
        st.plotly_chart(fig_corr, width="stretch")

    with col_a2:
        st.markdown("**สถิติผลตอบแทนและความเสี่ยงรายตัว**")
        asset_stats = pd.DataFrame({
            "สินทรัพย์": df_prices.columns,
            "ผลตอบแทนเฉลี่ย/ปี (%)": np.round(returns.mean() * 252 * 100, 2),
            "ความผันผวน/ปี (%)": np.round(returns.std() * np.sqrt(252) * 100, 2),
            "Sharpe รายตัว": np.round((returns.mean() * 252 - risk_free_rate) / (returns.std() * np.sqrt(252)), 2),
        })
        st.dataframe(asset_stats, width="stretch", hide_index=True)

with tab4:
    st.subheader("📖 ทฤษฎีและสมการคณิตศาสตร์ที่ใช้ในระบบ")
    st.markdown("ระบบพัฒนาตามหลักการ **Modern Portfolio Theory (MPT)** ของ Harry Markowitz ใช้อัลกอริทึม **SLSQP** หาค่าน้ำหนักที่เหมาะสมที่สุด")
    st.latex(r"\text{Maximize Sharpe Ratio: } \quad S_p = \frac{E(R_p) - R_f}{\sigma_p}")
    st.latex(r"\text{Minimize Volatility: } \quad \sigma_p = \sqrt{\sum_{i=1}^{n} \sum_{j=1}^{n} w_i w_j \sigma_{ij}}")
    st.latex(r"\sum_{i=1}^{n} w_i = 1 \quad \text{และ} \quad w_{\min} \le w_i \le w_{\max}")