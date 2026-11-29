"""Cross-country extension: the loop-gain test for 13 OECD economies.

Data (OECD SDMX, saved in data/raw):
  wages  DF_HOU_EAR   hourly earnings, manufacturing, quarterly, seasonally adjusted
  prices DF_PRICES_ALL CPI all items, quarterly index (seasonality removed with quarter dummies)
  slack  Economic Outlook annual unemployment rate (UNR), interpolated; West Germany before 1992
         from FRED LRUNTTTTDEQ156S
  institutions  ICTWSS union density (DF_TUD) and collective bargaining coverage (DF_CBC), annual

Tests
  1. Loop gain (same ADL method as analysis.py) for each country, 1960-1982 vs 1983-2019.
  2. Cross-section: is the post-1983 loop gain higher where unions are stronger?
  3. Pooled indexation regressions with country effects: pass-through interacted with the era,
     union density and bargaining coverage, so institutions are compared with the regime.
  4. Rolling 15-year loop gain for every country: when did the loop weaken, and was it simultaneous?

Outputs: results/panel_*.csv, figures/7_panel_*.png
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt

from analysis import passthrough, indexation, RES, FIG, HERE, INK, INK2, C_WAGE, C_PRICE

RAW = HERE / "data" / "raw"
COUNTRIES = ["BEL", "CAN", "DEU", "DNK", "FIN", "FRA", "GBR", "ITA", "JPN", "NLD", "NOR", "SWE", "USA"]
NAMES = {"BEL": "Belgium", "CAN": "Canada", "DEU": "Germany", "DNK": "Denmark", "FIN": "Finland", "FRA": "France",
         "GBR": "United Kingdom", "ITA": "Italy", "JPN": "Japan", "NLD": "Netherlands", "NOR": "Norway",
         "SWE": "Sweden", "USA": "United States"}


def qidx(s):
    return pd.PeriodIndex(s.str.replace("-", ""), freq="Q").to_timestamp()


def load_panel():
    ear = pd.read_csv(RAW / "oecd_hou_ear.csv", low_memory=False)
    ear = ear[(ear.FREQ == "Q") & (ear.ACTIVITY == "C") & (ear.SECTOR == "S1")]
    cpi = pd.read_csv(RAW / "oecd_cpi.csv")
    unr = pd.read_csv(RAW / "oecd_eo_unr.csv")
    tud = pd.read_csv(RAW / "oecd_tud_all.csv")
    cbc = pd.read_csv(RAW / "oecd_cbc_all.csv")
    de_old = pd.read_csv(RAW / "LRUNTTTTDEQ156S.csv", parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]

    def annual_to_q(df, c):
        s = df[df.REF_AREA == c].set_index("TIME_PERIOD").OBS_VALUE.sort_index()
        if s.empty:
            return pd.Series(dtype=float)
        s.index = pd.to_datetime(s.index.astype(str) + "-07-01")
        return s.resample("QS").interpolate(limit_area="inside")

    out = {}
    for c in COUNTRIES:
        e = ear[ear.REF_AREA == c]
        adj = "Y" if (e.ADJUSTMENT == "Y").any() else "N"
        w = e[e.ADJUSTMENT == adj].set_index("TIME_PERIOD").OBS_VALUE
        w.index = qidx(w.index.to_series())
        p = cpi[cpi.REF_AREA == c].set_index("TIME_PERIOD").OBS_VALUE
        p.index = qidx(p.index.to_series())
        u = annual_to_q(unr, c)
        if c == "DEU":
            u = pd.concat([de_old.loc[:"1991-12-31"].resample("QS").mean(), u.loc["1992":]])
        d = pd.DataFrame({"wage": w.sort_index(), "cpi": p.sort_index()}).dropna()
        d["u"] = u.reindex(d.index)
        d["dens"] = annual_to_q(tud, c).reindex(d.index)
        d["cov"] = annual_to_q(cbc, c).reindex(d.index)
        dp = 400 * np.log(d.cpi).diff()
        # remove CPI seasonality: subtract quarter-of-year means within each decade
        key = [d.index.quarter, d.index.year // 10]
        d["dp"] = dp - dp.groupby(key).transform("mean") + dp.groupby(d.index.year // 10).transform("mean")
        d["dw"] = 400 * np.log(d.wage).diff()
        d["p_yoy"] = 100 * (d.cpi / d.cpi.shift(4) - 1)
        d["w_yoy"] = 100 * (d.wage / d.wage.shift(4) - 1)
        out[c] = d.loc["1956":]
    return out


def gain(s):
    tw, sw = passthrough(s, "dw", "dp", se=True)
    tp, sp = passthrough(s, "dp", "dw", se=True)
    g = tw * tp
    sg = float(np.sqrt((tp * sw) ** 2 + (tw * sp) ** 2))
    from scipy.stats import norm
    return {"wage_from_price": tw, "price_from_wage": tp, "loop_gain": g, "se": sg,
            "p_gain_ge_1": float(1 - norm.cdf((1 - g) / sg)), "n": int(s[["dw", "dp", "u"]].dropna().shape[0])}


ERAS = [("1960-1982", "1960", "1982"), ("1983-2019", "1983", "2019")]


def country_gains(P):
    rows = []
    for c, d in P.items():
        for name, a, b in ERAS:
            s = d.loc[a:b]
            if s[["dw", "dp", "u"]].dropna().shape[0] < 40:
                continue
            r = gain(s)
            rows.append({"country": c, "era": name, "avg_inflation": s.p_yoy.mean(), "avg_density": s.dens.mean(),
                         "avg_coverage": s["cov"].mean(), **r})
    return pd.DataFrame(rows)


def cross_section(cg):
    post = cg[cg.era == "1983-2019"].dropna(subset=["avg_density", "loop_gain"])
    rows = []
    for x in ["avg_density", "avg_coverage"]:
        t = post.dropna(subset=[x])
        r = sm.OLS(t.loop_gain, sm.add_constant(t[x])).fit(cov_type="HC1")
        rows.append({"regressor": x, "slope_per_10pp": 10 * r.params[x], "se_per_10pp": 10 * r.bse[x],
                     "p": r.pvalues[x], "corr": t.loop_gain.corr(t[x]), "n": len(t)})
    # same for the change between eras
    piv = cg.pivot(index="country", columns="era", values="loop_gain").dropna()
    dd = cg.pivot(index="country", columns="era", values="avg_density").reindex(piv.index)
    chg = pd.DataFrame({"d_gain": piv["1983-2019"] - piv["1960-1982"], "d_dens": dd["1983-2019"] - dd["1960-1982"]}).dropna()
    r = sm.OLS(chg.d_gain, sm.add_constant(chg.d_dens)).fit(cov_type="HC1")
    rows.append({"regressor": "change in density (era 2 minus era 1) -> change in gain", "slope_per_10pp": 10 * r.params.d_dens,
                 "se_per_10pp": 10 * r.bse.d_dens, "p": r.pvalues.d_dens, "corr": chg.d_gain.corr(chg.d_dens), "n": len(chg)})
    return pd.DataFrame(rows)


def pooled(P):
    frames = []
    for c, d in P.items():
        f = pd.DataFrame({"w": d.w_yoy, "p": d.p_yoy, "p_l4": d.p_yoy.shift(4), "w_l4": d.w_yoy.shift(4),
                          "u": d.u.shift(1), "dens": d.dens, "cov": d["cov"],
                          "pre83": (d.index < "1983-01-01").astype(float), "country": c}, index=d.index)
        frames.append(f.loc["1961":"2019"])
    f = pd.concat(frames).dropna(subset=["w", "p", "p_l4", "w_l4", "u", "dens"])
    f["dens_c"] = (f.dens - f.dens.mean()) / 10
    rows = []
    for y, x, lab in [("w", "p_l4", "wages <- prices"), ("p", "w_l4", "prices <- wages")]:
        for spec in ["era only", "density only", "era + density", "era + density + coverage"]:
            g = f.copy()
            if "coverage" in spec:
                g = g.dropna(subset=["cov"]); g["cov_c"] = (g["cov"] - g["cov"].mean()) / 10
            X = pd.DataFrame({x: g[x], "u": g.u}, index=g.index)
            dummies = pd.get_dummies(g.country, drop_first=True, dtype=float)
            X = pd.concat([X.reset_index(drop=True), dummies.reset_index(drop=True)], axis=1)
            # country-specific pass-through intercepts
            for col in dummies.columns:
                X[f"x_{col}"] = X[x] * X[col]
            terms = []
            if "era" in spec: terms.append("pre83")
            if "density" in spec: terms.append("dens_c")
            if "coverage" in spec: terms.append("cov_c")
            for t in terms:
                X[t] = g[t].values
                X["x_" + t] = X[x] * X[t]
            res = sm.OLS(g[y].values, sm.add_constant(X)).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(g.country)[0]})
            row = {"equation": lab, "spec": spec, "n": int(res.nobs)}
            for t in terms:
                row[f"{t}_effect"] = res.params["x_" + t]
                row[f"{t}_p"] = res.pvalues["x_" + t]
            rows.append(row)
    return pd.DataFrame(rows)


def rolling(P, window=60, step=2):
    out = {}
    for c, d in P.items():
        s = d[["w_yoy", "p_yoy", "u"]].dropna()
        rows = []
        for i in range(0, len(s) - window + 1, step):
            w = s.iloc[i:i + window]
            rows.append({"end": w.index[-1], "g": indexation(w, "w_yoy", "p_yoy") * indexation(w, "p_yoy", "w_yoy")})
        out[c] = pd.DataFrame(rows).set_index("end").g
    R = pd.DataFrame(out)
    R.index = R.index.to_period("Q").to_timestamp()
    R = R.groupby(level=0).mean()
    return R


def figs(cg, R):
    # 1. dumbbell of loop gains by country
    piv = cg.pivot(index="country", columns="era", values="loop_gain").dropna().sort_values("1960-1982")
    fig, ax = plt.subplots(figsize=(8, 5))
    y = np.arange(len(piv))
    ax.hlines(y, piv["1983-2019"], piv["1960-1982"], color="#bbbbbb", lw=2)
    ax.scatter(piv["1960-1982"], y, color=C_PRICE, s=40, label="1960–1982", zorder=3)
    ax.scatter(piv["1983-2019"], y, color=C_WAGE, s=40, label="1983–2019", zorder=3)
    ax.axvline(1, color=INK2, ls="--", lw=1)
    ax.set_yticks(y, [NAMES[c] for c in piv.index])
    ax.set_xlabel("loop gain (wages←prices × prices←wages)")
    ax.legend(loc="lower right")
    ax.set_title("Loop gain by country and era (manufacturing wages, CPI)", loc="left", fontsize=10, color=INK)
    fig.tight_layout(); fig.savefig(FIG / "7_panel_gains.png"); plt.close(fig)
    # 2. rolling median and range
    fig, ax = plt.subplots(figsize=(9, 3.8))
    q = R.loc["1975":]
    ax.fill_between(q.index, q.quantile(0.25, axis=1), q.quantile(0.75, axis=1), color=C_WAGE, alpha=0.2, lw=0, label="middle half of countries")
    ax.plot(q.index, q.median(axis=1), color=INK, lw=2.4, label="median country")
    ax.axhline(1, color=INK2, ls="--", lw=1); ax.axhline(0, color=INK2, lw=0.8)
    ax.set_title("Rolling 15-year loop gain across 13 OECD economies (plotted at window end)", loc="left", fontsize=10, color=INK)
    ax.legend(loc="upper right")
    fig.tight_layout(); fig.savefig(FIG / "7_panel_rolling.png"); plt.close(fig)


def main():
    P = load_panel()
    cg = country_gains(P)
    cs = cross_section(cg)
    pl = pooled(P)
    R = rolling(P)
    cg.round(3).to_csv(RES / "panel_country_gains.csv", index=False)
    cs.round(4).to_csv(RES / "panel_cross_section.csv", index=False)
    pl.round(4).to_csv(RES / "panel_pooled.csv", index=False)
    R.round(3).to_csv(RES / "panel_rolling.csv")
    figs(cg, R)
    pd.set_option("display.width", 250)
    print(cg.round(2).to_string(index=False)); print()
    print(cs.round(3).to_string(index=False)); print()
    print(pl.round(3).to_string(index=False)); print()
    med = R.median(axis=1)
    yearly = med.groupby(med.index.year).mean()
    print("median rolling gain by window-end year:", yearly.loc[1975:].iloc[::3].round(2).to_dict())
    first_below = {c: R[c].loc["1976":][R[c].loc["1976":] < 0.3].index.min() for c in R}
    print("first window end with gain < 0.3 after 1975:", {c: (t.year if pd.notna(t) else None) for c, t in first_below.items()})

if __name__ == "__main__":
    main()
