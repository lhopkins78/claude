"""Empirical tests of the wage-price spiral hypothesis, US and UK, 1950s-2026.

Tests
  1. Granger causality between wage growth and price inflation (with unemployment as control),
     full sample and by monetary regime.
  2. Long-run pass-through: wages <- prices and prices <- wages, single-equation ADL models,
     and their product (the spiral "loop gain"). A self-sustaining spiral needs gain >= 1.
     Also estimated on rolling 20-year windows.
  3. VAR(4) impulse responses: does a price shock feed into wages and back into prices?
  4. Spiral-episode event study (Alvarez et al., IMF WP/22/221 definition): what happens
     in the 8 quarters after prices and wages accelerate together while real wages stagnate?

Run: python build_data.py && python analysis.py
Outputs: results/*.csv, results/summary.json, figures/*.png
"""
import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.api import VAR

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIG = HERE / "figures"
RES.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)

LAGS = 4
C_WAGE, C_PRICE, C_REAL, C_U = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "lines.linewidth": 2,
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
})

# Regimes: before / after the Volcker (US, 1979Q4) and Thatcher-era/MTFS (UK) disinflations,
# with the Great Moderation/inflation-targeting era ending before the pandemic.
SAMPLES = {
    "US": {"Full 1955-2026": ("1955", "2026"), "High-inflation era 1955-1982": ("1955", "1982"),
           "Anchored era 1983-2019": ("1983", "2019")},
    "UK": {"Full 1955-2026": ("1955", "2026"), "High-inflation era 1955-1982": ("1955", "1982"),
           "Anchored era 1983-2019": ("1983", "2019")},
}


def load(country):
    d = pd.read_csv(HERE / "data" / f"{country.lower()}_q.csv", index_col=0, parse_dates=True)
    out = pd.DataFrame(index=d.index)
    # annualised q/q log changes
    out["dp"] = 400 * np.log(d.cpi).diff()
    out["dw"] = 400 * np.log(d.wage).diff()
    out["u"] = d.unemp
    # year-on-year rates for descriptives / episodes
    out["p_yoy"] = 100 * (d.cpi / d.cpi.shift(4) - 1)
    out["w_yoy"] = 100 * (d.wage / d.wage.shift(4) - 1)
    out["rw_yoy"] = out.w_yoy - out.p_yoy
    if "prod" in d:
        out["dprod"] = 400 * np.log(d["prod"]).diff()
        out["dulc"] = 400 * np.log(d.ulc).diff()
    return out


def lagmat(df, cols, lags):
    X = pd.DataFrame(index=df.index)
    for c in cols:
        for k in range(1, lags + 1):
            X[f"{c}_l{k}"] = df[c].shift(k)
    return X


def granger(df, y, x, lags=LAGS, control="u"):
    """F-test that lags of x add nothing to an equation for y (own lags + lagged control). HAC SEs."""
    X = lagmat(df, [y, x, control], lags)
    data = pd.concat([df[y], X], axis=1).dropna()
    res = sm.OLS(data[y], sm.add_constant(data.drop(columns=y))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    names = [f"{x}_l{k}" for k in range(1, lags + 1)]
    R = np.zeros((lags, len(res.params)))
    for i, n in enumerate(names):
        R[i, list(res.params.index).index(n)] = 1
    ft = res.f_test(R)
    s = res.params[names].sum()
    own = res.params[[f"{y}_l{k}" for k in range(1, lags + 1)]].sum()
    return {"F": float(ft.fvalue), "p": float(ft.pvalue), "sum_x": float(s),
            "long_run": float(s / (1 - own)) if own < 0.98 else np.nan, "n": int(res.nobs)}


def passthrough(df, y, x, lags=LAGS, control="u", se=False):
    """Long-run multiplier of x on y in an ADL(lags) with contemporaneous + lagged x.
    With se=True also returns its delta-method standard error (HAC covariance)."""
    X = lagmat(df, [y, x, control], lags)
    X[f"{x}_l0"] = df[x]
    data = pd.concat([df[y], X], axis=1).dropna()
    res = sm.OLS(data[y], sm.add_constant(data.drop(columns=y))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    xs = [f"{x}_l{k}" for k in range(0, lags + 1)]
    ys = [f"{y}_l{k}" for k in range(1, lags + 1)]
    bx, by = res.params[xs].sum(), res.params[ys].sum()
    lr = bx / (1 - by)
    if not se:
        return lr
    g = pd.Series(0.0, index=res.params.index)
    g[xs] = 1 / (1 - by)
    g[ys] = bx / (1 - by) ** 2
    V = res.cov_params()
    return lr, float(np.sqrt(g @ V @ g))


def loop_gain_table(df, sub):
    """Loop gain = (wage pass-through from prices) x (price pass-through from wages).
    90% CI by the delta method, treating the two equations' estimates as independent."""
    rows = []
    for name, (a, b) in sub.items():
        s = df.loc[a:b]
        tw, sw = passthrough(s, "dw", "dp", se=True)  # wages respond to prices
        tp, sp = passthrough(s, "dp", "dw", se=True)  # prices respond to wages
        g = tw * tp
        sg = np.sqrt((tp * sw) ** 2 + (tw * sp) ** 2)
        rows.append({"sample": name, "wage_from_price": tw, "wfp_se": sw, "price_from_wage": tp, "pfw_se": sp,
                     "loop_gain": g, "gain_90ci_lo": g - 1.645 * sg, "gain_90ci_hi": g + 1.645 * sg,
                     "p_gain_ge_1": float(1 - __import__("scipy.stats").stats.norm.cdf((1 - g) / sg))})
    return pd.DataFrame(rows)


def indexation(df, y, x):
    """Coefficient on last year's x (y/y, lagged 4 quarters) in a regression for this year's y (y/y),
    controlling for lagged unemployment. No lagged dependent variable, so it stays well defined even
    when inflation is near a unit root (unlike the ADL long-run multiplier)."""
    d = pd.DataFrame({"y": df[y], "x": df[x].shift(4), "u": df["u"].shift(1)}).dropna()
    return sm.OLS(d.y, sm.add_constant(d[["x", "u"]])).fit().params["x"]


def rolling_passthrough(df, window=80, step=2):
    """Rolling 20-year one-year-ahead indexation coefficients and their product."""
    s = df[["w_yoy", "p_yoy", "u"]].dropna()
    out = []
    for i in range(0, len(s) - window + 1, step):
        w = s.iloc[i:i + window]
        out.append({"end": w.index[-1], "wage_from_price": indexation(w, "w_yoy", "p_yoy"),
                    "price_from_wage": indexation(w, "p_yoy", "w_yoy")})
    r = pd.DataFrame(out).set_index("end")
    r["loop_gain"] = r.wage_from_price * r.price_from_wage
    return r


def var_irfs(df, a, b, h=16):
    s = df.loc[a:b, ["u", "dw", "dp"]].dropna()  # ordering: slack, wages, prices
    m = VAR(s).fit(LAGS)
    irf = m.irf(h)
    # orthogonalised IRFs scaled to a 1pp (annualised) impact shock in own variable
    oi = irf.orth_irfs
    names = list(s.columns)
    iw, ip = names.index("dw"), names.index("dp")
    p_shock = oi[:, :, ip] / oi[0, ip, ip]
    w_shock = oi[:, :, iw] / oi[0, iw, iw]
    eig = np.max(np.abs(m.roots ** -1))  # largest companion eigenvalue modulus
    return {
        "price_shock_on_wages": p_shock[:, iw], "price_shock_on_prices": p_shock[:, ip],
        "wage_shock_on_prices": w_shock[:, ip], "wage_shock_on_wages": w_shock[:, iw],
        "max_eigen": float(eig),
    }


def episodes(df, horizon=8):
    """Alvarez et al. (2022): >=3 of 4 consecutive quarters with rising y/y CPI inflation and
    rising y/y nominal wage growth, with real wage growth falling or flat and unemployment flat
    or falling.  Non-overlapping: a new episode needs `horizon` quarters since the last one."""
    d = df[["p_yoy", "w_yoy", "rw_yoy", "u"]].dropna().copy()
    acc_p = d.p_yoy.diff() > 0
    acc_w = d.w_yoy.diff() > 0
    rw_ok = d.rw_yoy.diff() <= 0
    u_ok = d.u.diff() <= 0.05
    cond = (acc_p & acc_w).astype(int)
    hit = (cond.rolling(4).sum() >= 3) & (rw_ok.rolling(4).sum() >= 3) & (u_ok.rolling(4).sum() >= 3)
    starts, last = [], None
    for t in d.index[hit]:
        if last is None or (d.index.get_loc(t) - d.index.get_loc(last)) >= horizon:
            starts.append(t)
            last = t
    rows, paths = [], []
    for t in starts:
        i = d.index.get_loc(t)
        if i + horizon >= len(d):
            fwd = d.iloc[i:]
        else:
            fwd = d.iloc[i:i + horizon + 1]
        row = {"start": t.strftime("%Y") + f"Q{(t.month - 1) // 3 + 1}",
               "infl_t": d.p_yoy.iloc[i], "wage_t": d.w_yoy.iloc[i], "realw_t": d.rw_yoy.iloc[i],
               "u_t": d.u.iloc[i]}
        if len(fwd) == horizon + 1:
            row.update({"infl_t8": fwd.p_yoy.iloc[-1], "wage_t8": fwd.w_yoy.iloc[-1],
                        "realw_t8": fwd.rw_yoy.iloc[-1], "u_t8": fwd.u.iloc[-1]})
            rel = fwd.reset_index(drop=True)[["p_yoy", "w_yoy", "rw_yoy"]] - fwd.iloc[0][["p_yoy", "w_yoy", "rw_yoy"]].values
            rel["start"] = row["start"]
            rel["k"] = range(horizon + 1)
            paths.append(rel)
        rows.append(row)
    ep = pd.DataFrame(rows)
    if "infl_t8" in ep:
        ep["infl_higher_after_8q"] = ep.infl_t8 > ep.infl_t
    return ep, (pd.concat(paths) if paths else pd.DataFrame())


def sustained_spiral_spells(df, min_len=5):
    """Stricter, 'textbook' spiral: y/y CPI inflation AND y/y wage growth both rising in at least
    min_len of 8 consecutive quarters (a self-reinforcing acceleration, not a one-off jump)."""
    d = df[["p_yoy", "w_yoy"]].dropna()
    both = ((d.p_yoy.diff() > 0) & (d.w_yoy.diff() > 0)).astype(int)
    flag = both.rolling(8).sum() >= min_len
    spells, cur = [], None
    for t, f in flag.items():
        if f and cur is None:
            cur = [t, t]
        elif f:
            cur[1] = t
        elif cur is not None:
            spells.append(cur)
            cur = None
    if cur:
        spells.append(cur)
    q = lambda t: f"{t.year}Q{(t.month - 1) // 3 + 1}"
    # flag marks the END of the 8-quarter window; report the window
    merged = []
    for a, b in spells:
        a = a - pd.DateOffset(months=21)
        if merged and a <= merged[-1][1]:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return [(q(a), q(b)) for a, b in merged]


def decade_table(df):
    t = df[["p_yoy", "w_yoy", "rw_yoy", "u"]].copy()
    t["decade"] = (t.index.year // 10) * 10
    t = t.loc["1955":]
    g = t.groupby("decade").mean().round(1)
    g.columns = ["CPI inflation %", "Nominal wage growth %", "Real wage growth %", "Unemployment %"]
    return g


def corr_leadlag(df, a, b, k=8):
    s = df.loc[a:b, ["p_yoy", "w_yoy"]].dropna()
    return {j: float(s.w_yoy.corr(s.p_yoy.shift(j))) for j in range(-k, k + 1)}


# ---------------------------------------------------------------- figures
def fig_history(data, eps):
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True)
    for ax, c in zip(axes, ["US", "UK"]):
        d = data[c].loc["1950":]
        ax.plot(d.index, d.w_yoy, color=C_WAGE, label="Nominal wage growth")
        ax.plot(d.index, d.p_yoy, color=C_PRICE, label="CPI inflation")
        ax.axhline(0, color=INK2, lw=0.8)
        for s in eps[c].start:
            t = pd.Period(s, "Q").to_timestamp()
            ax.axvspan(t, t + pd.DateOffset(months=24), color="#999999", alpha=0.13, lw=0)
        ax.set_title(f"{c}: wage growth vs CPI inflation, % y/y (shaded: spiral-type episodes, 8 quarters)",
                     loc="left", fontsize=10.5, color=INK)
        last = d.dropna(subset=["w_yoy"]).iloc[-1]
        ax.annotate("Wages", (d.index[-1], last.w_yoy), xytext=(6, 4), textcoords="offset points", color=INK, fontsize=9)
        ax.annotate("Prices", (d.index[-1], last.p_yoy), xytext=(6, -10), textcoords="offset points", color=INK, fontsize=9)
    axes[0].legend(loc="upper right", ncol=2)
    fig.tight_layout()
    fig.savefig(FIG / "1_history.png")
    plt.close(fig)


def fig_rolling(roll):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, c in zip(axes, ["US", "UK"]):
        r = roll[c]
        ax.plot(r.index, r.wage_from_price, color=C_WAGE, label="Wages ← last year's inflation")
        ax.plot(r.index, r.price_from_wage, color=C_PRICE, label="Prices ← last year's wage growth")
        ax.plot(r.index, r.loop_gain, color=INK, lw=2.4, label="Loop gain (product)")
        ax.axhline(1, color=INK2, lw=1, ls="--")
        ax.text(r.index[-1], 1.03, "spiral threshold", color=INK2, fontsize=8.5, va="bottom", ha="right")
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_title(f"{c}: rolling 20-year window (plotted at window end)", loc="left", fontsize=10, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=9, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout()
    fig.savefig(FIG / "2_rolling_passthrough.png")
    plt.close(fig)


def fig_irfs(irfs):
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True)
    regimes = [("High-inflation era 1955-1982", "-", "1955–82"), ("Anchored era 1983-2019", "--", "1983–2019")]
    for j, c in enumerate(["US", "UK"]):
        for i, (key, lab) in enumerate([("price_shock_on_wages", "Wage growth after a 1pp price-inflation shock"),
                                        ("wage_shock_on_prices", "Price inflation after a 1pp wage-growth shock")]):
            ax = axes[i, j]
            for reg, ls, short in regimes:
                y = irfs[c][reg][key]
                ax.plot(range(len(y)), y, color=C_WAGE if i == 0 else C_PRICE, ls=ls, label=short)
            ax.axhline(0, color=INK2, lw=0.8)
            ax.set_title(f"{c}: {lab}", loc="left", fontsize=9.5, color=INK)
            if i == 1:
                ax.set_xlabel("quarters after shock")
            ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG / "3_var_irfs.png")
    plt.close(fig)


def fig_events(paths):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, c in zip(axes, ["US", "UK"]):
        p = paths[c]
        m = p.groupby("k")[["p_yoy", "w_yoy", "rw_yoy"]].median()
        for col, colr, lab in [("p_yoy", C_PRICE, "CPI inflation"), ("w_yoy", C_WAGE, "Nominal wage growth"),
                               ("rw_yoy", C_REAL, "Real wage growth")]:
            for _, g in p.groupby("start"):
                ax.plot(g.k, g[col], color=colr, alpha=0.12, lw=1)
            ax.plot(m.index, m[col], color=colr, lw=2.4, label=lab)
        ax.axhline(0, color=INK2, lw=0.8)
        n = p.start.nunique()
        ax.set_title(f"{c}: after a spiral-type episode starts (n={n})\nchange vs start quarter, pp; median bold",
                     loc="left", fontsize=10, color=INK)
        ax.set_xlabel("quarters after episode start")
    axes[0].legend(fontsize=8.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "4_episode_paths.png")
    plt.close(fig)


def fig_recent(data):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, c in zip(axes, ["US", "UK"]):
        d = data[c].loc["2019":]
        ax.plot(d.index, d.w_yoy, color=C_WAGE, label="Nominal wage growth")
        ax.plot(d.index, d.p_yoy, color=C_PRICE, label="CPI inflation")
        ax.fill_between(d.index, d.rw_yoy, 0, color=C_REAL, alpha=0.25, lw=0, label="Real wage growth")
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_title(f"{c}: 2019–2026, % y/y", loc="left", fontsize=10, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=9, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout()
    fig.savefig(FIG / "5_recent.png")
    plt.close(fig)


def main():
    data = {c: load(c) for c in ["US", "UK"]}
    summary = {}
    gr_rows, lg_tabs, irfs, roll, eps, paths = [], [], {}, {}, {}, {}
    for c in ["US", "UK"]:
        df = data[c]
        for name, (a, b) in SAMPLES[c].items():
            s = df.loc[a:b]
            for y, x, lab in [("dw", "dp", "prices → wages"), ("dp", "dw", "wages → prices")]:
                g = granger(s, y, x)
                gr_rows.append({"country": c, "sample": name, "direction": lab, **g})
        lt = loop_gain_table(df, SAMPLES[c])
        lt.insert(0, "country", c)
        lg_tabs.append(lt)
        irfs[c] = {name: var_irfs(df, a, b) for name, (a, b) in SAMPLES[c].items()}
        roll[c] = rolling_passthrough(df)
        eps[c], paths[c] = episodes(df)
        summary[c] = {
            "decades": decade_table(df).reset_index().to_dict(orient="records"),
            "sustained_spirals": sustained_spiral_spells(df),
            "leadlag_full": corr_leadlag(df, "1955", "2026"),
            "var_max_eigen": {k: v["max_eigen"] for k, v in irfs[c].items()},
            "irf_cum8": {k: {"wages_after_price_shock": float(v["price_shock_on_wages"][:9].sum() / 4),
                             "prices_after_wage_shock": float(v["wage_shock_on_prices"][:9].sum() / 4)}
                         for k, v in irfs[c].items()},
        }
        e = eps[c]
        done = e.dropna(subset=["infl_t8"]) if "infl_t8" in e else e
        summary[c]["episodes"] = {
            "n": int(len(e)), "n_with_8q": int(len(done)),
            "share_infl_higher_after_8q": float(done.infl_higher_after_8q.mean()) if len(done) else None,
            "median_change_infl_8q": float((done.infl_t8 - done.infl_t).median()) if len(done) else None,
            "median_change_realw_8q": float((done.realw_t8 - done.realw_t).median()) if len(done) else None,
        }
        e.round(2).to_csv(RES / f"episodes_{c}.csv", index=False)
        decade_table(df).to_csv(RES / f"decades_{c}.csv")
        roll[c].round(3).to_csv(RES / f"rolling_passthrough_{c}.csv")

    gr = pd.DataFrame(gr_rows)
    gr.round(4).to_csv(RES / "granger.csv", index=False)
    lg = pd.concat(lg_tabs)
    lg.round(3).to_csv(RES / "loop_gain.csv", index=False)
    summary["granger"] = gr.round(4).to_dict(orient="records")
    summary["loop_gain"] = lg.round(3).to_dict(orient="records")

    # US robustness: prices vs unit labour costs (productivity-adjusted wages)
    us = data["US"].copy()
    us["dw"] = us["dulc"]
    summary["US_ulc_granger"] = [
        {"sample": n, "direction": lab, **granger(us.loc[a:b], y, x)}
        for n, (a, b) in SAMPLES["US"].items()
        for y, x, lab in [("dw", "dp", "prices → ULC"), ("dp", "dw", "ULC → prices")]]
    summary["US_ulc_loop_gain"] = loop_gain_table(us, SAMPLES["US"]).round(3).to_dict(orient="records")
    # UK robustness: start in 1963 when monthly earnings data begin
    uk63 = {"Full 1963-2026": ("1963", "2026"), "High-inflation era 1963-1982": ("1963", "1982")}
    summary["UK_1963_loop_gain"] = loop_gain_table(data["UK"], uk63).round(3).to_dict(orient="records")

    with open(RES / "summary.json", "w") as f:
        json.dump(summary, f, indent=1, default=str)

    fig_history(data, eps)
    fig_rolling(roll)
    fig_irfs(irfs)
    fig_events(paths)
    fig_recent(data)

    pd.set_option("display.width", 200)
    print(gr.round(3).to_string(index=False))
    print(lg.round(2).to_string(index=False))
    for c in ["US", "UK"]:
        print(c, json.dumps({k: summary[c][k] for k in ["sustained_spirals", "var_max_eigen", "irf_cum8", "episodes"]}, indent=1, default=str))
        print(eps[c].round(1).to_string(index=False))
        print(decade_table(data[c]))
    print(json.dumps({k: summary[k] for k in ["US_ulc_granger", "US_ulc_loop_gain", "UK_1963_loop_gain"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
