import numpy as np
from scipy.optimize import minimize


def get_portfolio_metrics(weights, mean_ret, cov_mat, risk_free_rate=0.04):
    """คำนวณผลตอบแทนคาดหวัง ความผันผวน และ Sharpe Ratio"""
    ret = np.sum(mean_ret * weights)
    vol = np.sqrt(np.dot(weights.T, np.dot(cov_mat, weights)))
    sharpe = (ret - risk_free_rate) / vol if vol > 0 else 0
    return ret, vol, sharpe


def optimize_portfolio(train_ret, min_w, max_w, mode, risk_free_rate=0.04):
    """หาสัดส่วนน้ำหนักที่เหมาะสมที่สุดด้วยวิธี SLSQP"""
    num_assets = len(train_ret.columns)
    mean_ret = train_ret.mean() * 252
    cov_mat = train_ret.cov() * 252

    effective_min_w = max(min(min_w, (1.0 / num_assets) - 0.01), 0.0)
    effective_max_w = min(max(max_w, (1.0 / num_assets) + 0.05), 1.0)

    constraints = {"type": "eq", "fun": lambda x: np.sum(x) - 1.0}
    bounds = tuple((effective_min_w, effective_max_w) for _ in range(num_assets))
    init_guess = np.array([1.0 / num_assets] * num_assets)

    if "Max Sharpe" in mode:
        obj_func = lambda w: -get_portfolio_metrics(
            w, mean_ret, cov_mat, risk_free_rate
        )[2]
    else:
        obj_func = lambda w: get_portfolio_metrics(
            w, mean_ret, cov_mat, risk_free_rate
        )[1]

    res = minimize(
        obj_func,
        init_guess,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )
    return res.x, mean_ret, cov_mat


def calculate_backtest_stats(
    daily_ret, cum_val, initial_budget, risk_free_rate=0.04
):
    """คำนวณตัวชี้วัดประสิทธิภาพจากการทดสอบย้อนหลัง"""
    total_return = (cum_val.iloc[-1] / initial_budget - 1) * 100
    ann_vol = daily_ret.std() * np.sqrt(252) * 100
    ann_ret = daily_ret.mean() * 252
    sharpe = (ann_ret - risk_free_rate) / (daily_ret.std() * np.sqrt(252))

    rolling_max = cum_val.cummax()
    drawdown = ((cum_val - rolling_max) / rolling_max) * 100
    max_dd = drawdown.min()
    return total_return, ann_vol, sharpe, max_dd, drawdown


def simulate_efficient_frontier(
    mean_ret, cov_mat, num_assets, num_sim=1500, risk_free_rate=0.04
):
    """จำลองพอร์ตแบบสุ่ม Monte Carlo เพื่อวาดกราฟ Efficient Frontier"""
    np.random.seed(42)
    sim_weights = np.random.dirichlet(np.ones(num_assets), size=num_sim)
    sim_rets = sim_weights.dot(mean_ret) * 100
    sim_vols = (
        np.sqrt(
            np.einsum(
                "ij,jk,ik->i", sim_weights, cov_mat, sim_weights
            )
        )
        * 100
    )
    sim_sharpes = (sim_rets / 100 - risk_free_rate) / (sim_vols / 100)
    return sim_vols, sim_rets, sim_sharpes