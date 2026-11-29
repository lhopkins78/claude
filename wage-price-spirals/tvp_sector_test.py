"""Two extensions for the US and UK.

1. Time-varying pass-through (Kalman filter / smoother).
   y_t = a_t + b_t * x_{t-1} + c_t * u_{t-1} + e_t,  coefficients follow random walks.
   Wage equation: y = wage growth (y/y), x = CPI inflation (y/y).
   Price equation: y = CPI inflation (y/y), x = wage growth (y/y).
   The slope's drift is calibrated (sd 0.03 a quarter; 0.015 and 0.06 as sensitivity checks)
   because maximum likelihood piles up at zero drift; the measurement noise is estimated. The loop gain at each date is b_w,t * b_p,t,
   with a 90% band from the smoothed variances (delta method, equations treated as independent).

2. Services vs goods.
   US: CPI services (CUSR0000SAS) and commodities (CUSR0000SAC), 1956-2026, wages = compensation
   per hour (nonfarm business). UK: ONS CPI services (D7F5) and goods (D7F4), 1988-2026, wages = AWE.
   Long-run pass-through from wages into each price index (same ADL as analysis.py) and the loop gain
   using each index, by era.

Outputs: results/tvp_*.csv, results/sector_*.csv
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

from analysis import load, passthrough, RES, HERE

RAW = HERE / "data" / "raw"


# ------------------------------------------------------------------ Kalman TVP regression
def kalman(y, X, logv):
    n, k = X.shape
    s2e = np.exp(logv[0]); Q = np.diag(np.exp(logv[1:]))
    b = np.linalg.lstsq(X[:20], y[:20], rcond=None)[0]
    P = np.eye(k) * 10.0
    bs, Ps, bp, Pp, ll = [], [], [], [], 0.0
    for t in range(n):
        Pt = P + Q                      # predict
        bp.append(b.copy()); Pp.append(Pt.copy())
        x = X[t]; f = x @ Pt @ x + s2e; v = y[t] - x @ b
        K = Pt @ x / f
        b = b + K * v; P = Pt - np.outer(K, x) @ Pt
        bs.append(b.copy()); Ps.append(P.copy())
        if t >= 8:
            ll += -0.5 * (np.log(2 * np.pi * f) + v * v / f)
    return ll, np.array(bs), np.array(Ps), np.array(bp), np.array(Pp)


def smooth(bs, Ps, bp, Pp):
    n = len(bs); bsm = bs.copy(); Psm = Ps.copy()
    for t in range(n - 2, -1, -1):
        J = Ps[t] @ np.linalg.inv(Pp[t + 1])
        bsm[t] = bs[t] + J @ (bsm[t + 1] - bp[t + 1])
        Psm[t] = Ps[t] + J @ (Psm[t + 1] - Pp[t + 1]) @ J.T
    return bsm, Psm


def tvp(df, y, x, slope_sd=0.03):
    """Random-walk coefficients with the slope's quarterly drift calibrated (slope_sd) and only the
    measurement noise estimated. Maximum likelihood on all variances piles up at zero drift
    (a known problem), so the drift is set and its effect checked with a sensitivity run."""
    d = pd.DataFrame({"y": df[y], "x": df[x].shift(1), "u": df["u"].shift(1)}).dropna()
    Y = d.y.values; X = np.column_stack([np.ones(len(d)), d.x.values, d.u.values])
    fixed = np.log(np.array([0.10, slope_sd, 0.02]) ** 2)
    obj = lambda le: -kalman(Y, X, np.concatenate([le, fixed]))[0]
    res = minimize(obj, np.array([0.0]), method="Nelder-Mead")
    lv = np.concatenate([res.x, fixed])
    _, bs, Ps, bp, Pp = kalman(Y, X, lv)
    bsm, Psm = smooth(bs, Ps, bp, Pp)
    return pd.DataFrame({"b": bsm[:, 1], "se": np.sqrt(Psm[:, 1, 1])}, index=d.index), lv


def tvp_loop(country, slope_sd=0.03):
    df = load(country).loc["1955":]
    w, vw = tvp(df, "w_yoy", "p_yoy", slope_sd)
    p, vp = tvp(df, "p_yoy", "w_yoy", slope_sd)
    t = w.join(p, lsuffix="_w", rsuffix="_p", how="inner")
    t["gain"] = t.b_w * t.b_p
    t["gain_se"] = np.sqrt((t.b_p * t.se_w) ** 2 + (t.b_w * t.se_p) ** 2)
    t["lo90"] = t.gain - 1.645 * t.gain_se
    t["hi90"] = t.gain + 1.645 * t.gain_se
    return t


# ------------------------------------------------------------------ services vs goods
def fred_q(sid):
    d = pd.read_csv(RAW / f"{sid}.csv", parse_dates=["observation_date"]).set_index("observation_date")[sid]
    return pd.to_numeric(d, errors="coerce").resample("QS").mean()


def ons_m(fname):
    df = pd.read_csv(RAW / fname, header=None, names=["d", "v"], dtype=str)
    df = df[df.d.str.match(r"^\d{4} [A-Z]{3}$", na=False)]
    s = pd.Series(df.v.astype(float).values, index=pd.to_datetime(df.d, format="%Y %b"))
    return s.resample("QS").mean()


def sector():
    rows = []
    us = load("US")
    us_sets = {"services": fred_q("CUSR0000SAS"), "goods": fred_q("CUSR0000SAC")}
    uk = load("UK")
    uk_sets = {"services": ons_m("ons_d7f5.csv"), "goods": ons_m("ons_d7f4.csv")}
    eras = {"US": [("1957-1982", "1957", "1982"), ("1983-2019", "1983", "2019"), ("1983-2026", "1983", "2026")],
            "UK": [("1989-2019", "1989", "2019"), ("1989-2026", "1989", "2026")]}
    for c, base, sets in [("US", us, us_sets), ("UK", uk, uk_sets)]:
        for name, idx in sets.items():
            d = base.copy()
            d["dp"] = 400 * np.log(idx.reindex(d.index)).diff()
            for era, a, b in eras[c]:
                s = d.loc[a:b]
                tw, sw = passthrough(s, "dw", "dp", se=True)
                tp, sp = passthrough(s, "dp", "dw", se=True)
                g = tw * tp; sg = float(np.sqrt((tp * sw) ** 2 + (tw * sp) ** 2))
                rows.append({"country": c, "prices": name, "era": era, "prices_from_wages": tp, "pfw_se": sp,
                             "wages_from_prices": tw, "wfp_se": sw, "loop_gain": g, "gain_se": sg,
                             "p_gain_ge_1": float(1 - norm.cdf((1 - g) / sg))})
    return pd.DataFrame(rows)


def recent_sector_series():
    """y/y services and goods inflation since 2015, for the page chart."""
    out = {}
    for c, sets in [("US", {"services": fred_q("CUSR0000SAS"), "goods": fred_q("CUSR0000SAC")}),
                    ("UK", {"services": ons_m("ons_d7f5.csv"), "goods": ons_m("ons_d7f4.csv")})]:
        base = load(c)
        f = pd.DataFrame({k: 100 * (v / v.shift(4) - 1) for k, v in sets.items()})
        f["wages"] = base.w_yoy
        out[c] = f.loc["2015":].round(2)
    return out


def main():
    pd.set_option("display.width", 220)
    for c in ["US", "UK"]:
        t = tvp_loop(c)
        t.round(3).to_csv(RES / f"tvp_{c}.csv")
        yr = t.groupby(t.index.year)[["b_w", "b_p", "gain", "lo90", "hi90"]].mean()
        print(c, "TVP loop gain (annual averages, selected years)")
        print(yr.loc[[1960, 1965, 1970, 1974, 1977, 1980, 1985, 1990, 1995, 2000, 2010, 2019, 2022, 2024, 2026]].round(2).to_string())
        print("years with lower 90% bound >= 1:", sorted(set(t.index[t.lo90 >= 1].year)))
        print("years with point gain >= 1:", sorted(set(t.index[t.gain >= 1].year)))
        for sd in [0.015, 0.06]:
            ts = tvp_loop(c, sd)
            ys = ts.groupby(ts.index.year).gain.mean()
            print(f"  sensitivity slope_sd={sd}: peak year {ys.idxmax()} gain {ys.max():.2f}; 1990s avg {ys.loc[1990:1999].mean():.2f}; 2022 {ys.loc[2022]:.2f}; 2026 {ys.loc[2026]:.2f}")
            ts.round(3).to_csv(RES / f"tvp_{c}_sd{sd}.csv")
    s = sector()
    s.round(3).to_csv(RES / "sector_passthrough.csv", index=False)
    print(s.round(2).to_string(index=False))
    for c, f in recent_sector_series().items():
        f.to_csv(RES / f"sector_recent_{c}.csv")


if __name__ == "__main__":
    main()
