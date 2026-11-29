"""Does union density explain wage-price pass-through, once the inflation regime is controlled for?

Union density: OECD/AIAS ICTWSS via OECD SDMX (DF_TUD), % of employees, annual from 1960,
interpolated to quarters.

Specification (indexation regression, y/y rates, HAC SEs):
  w_t = a + (b0 + b1*dens_t + b2*regime_t) * p_{t-4} + c*u_{t-1} + d*dens_t + e*regime_t
and the same for prices on lagged wages. dens is centred on its sample mean so b0 is the
pass-through at average density. Regime is measured two ways:
  (a) a pre-1983 dummy;
  (b) trend inflation (5-year trailing average of CPI inflation), a proxy for unanchored expectations.
Run for each country separately and for a pooled US+UK panel with country fixed effects.

Outputs: results/union_tests.csv, results/union_subperiods.csv, figures/6_union_density.png
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt

from analysis import load, FIG, RES, INK, INK2, C_WAGE, C_PRICE, indexation

HERE = FIG.parent


def density():
    d = pd.read_csv(HERE / "data" / "raw" / "oecd_tud.csv")
    p = d.pivot(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE")
    p.index = pd.to_datetime(p.index.astype(str) + "-07-01")
    q = p.resample("QS").interpolate()
    return {"US": q["USA"], "UK": q["GBR"]}


def frame(country, dens):
    d = load(country)
    out = pd.DataFrame({
        "w": d.w_yoy, "p": d.p_yoy, "u": d.u.shift(1),
        "p_l4": d.p_yoy.shift(4), "w_l4": d.w_yoy.shift(4),
        "dens": dens[country].reindex(d.index),
        "pre83": (d.index < "1983-01-01").astype(float),
        "trend": d.p_yoy.rolling(20).mean().shift(4),
    }, index=d.index)
    out["country"] = country
    return out.loc["1961":"2026"].dropna()


def fit(df, y, x, regime, pooled=False):
    d = df.copy()
    d["dens_c"] = d.dens - d.dens.mean()
    d["reg_c"] = d[regime] - (d[regime].mean() if regime == "trend" else 0)
    X = pd.DataFrame({x: d[x], "x_dens": d[x] * d.dens_c, "x_reg": d[x] * d.reg_c,
                      "dens_c": d.dens_c, "reg_c": d.reg_c, "u": d.u})
    if pooled:
        X["uk"] = (d.country == "UK").astype(float)
        X["x_uk"] = X[x] * X["uk"]
    res = sm.OLS(d[y], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
    sd = d.dens.std()
    return {
        "pass_through_at_mean_density": res.params[x],
        "effect_of_+10pp_density": 10 * res.params["x_dens"], "se_+10pp": 10 * res.bse["x_dens"],
        "p_density": res.pvalues["x_dens"],
        "regime_interaction": res.params["x_reg"], "p_regime": res.pvalues["x_reg"],
        "density_sd": sd, "n": int(res.nobs),
    }


def subperiods(dens):
    """Indexation coefficients where density and regime pull in different directions."""
    rows = []
    spec = {"US": [("1961-1972", "1961", "1972"), ("1973-1982", "1973", "1982"), ("1983-1995", "1983", "1995"),
                   ("2008-2026", "2008", "2026")],
            "UK": [("1961-1972", "1961", "1972"), ("1973-1982", "1973", "1982"), ("1983-1995", "1983", "1995"),
                   ("2008-2026", "2008", "2026")]}
    for c, periods in spec.items():
        d = load(c)
        for name, a, b in periods:
            s = d.loc[a:b]
            rows.append({"country": c, "period": name, "avg_density": dens[c].loc[a:b].mean(),
                         "avg_inflation": s.p_yoy.mean(),
                         "wages_from_prices": indexation(s, "w_yoy", "p_yoy"),
                         "prices_from_wages": indexation(s, "p_yoy", "w_yoy")})
    t = pd.DataFrame(rows)
    t["loop_gain"] = t.wages_from_prices * t.prices_from_wages
    return t


def fig(dens):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=False)
    for ax, c in zip(axes, ["US", "UK"]):
        r = pd.read_csv(RES / f"rolling_passthrough_{c}.csv", index_col=0, parse_dates=True)
        # average density over each 20-year window
        dm = dens[c]
        avg = [dm.loc[t - pd.DateOffset(years=20):t].mean() for t in r.index]
        sc = ax.scatter(avg, r.loop_gain, c=r.index.year, cmap="viridis", s=14)
        ax.axhline(1, color=INK2, ls="--", lw=1)
        ax.set_xlabel("average union density in window, % of employees")
        ax.set_title(f"{c}: rolling loop gain vs union density", loc="left", fontsize=10, color=INK)
    fig.colorbar(sc, ax=axes, label="window end year")
    fig.savefig(FIG / "6_union_density.png")
    plt.close(fig)


def main():
    dens = density()
    frames = {c: frame(c, dens) for c in ["US", "UK"]}
    frames["Pooled"] = pd.concat([frames["US"], frames["UK"]])
    rows = []
    for c, df in frames.items():
        for regime in ["pre83", "trend"]:
            for y, x, lab in [("w", "p_l4", "wages <- prices"), ("p", "w_l4", "prices <- wages")]:
                r = fit(df, y, x, regime, pooled=(c == "Pooled"))
                rows.append({"sample": c, "regime_control": regime, "equation": lab, **r})
    t = pd.DataFrame(rows)
    t.round(4).to_csv(RES / "union_tests.csv", index=False)
    # density effect without any regime control, for comparison
    base = []
    for c, df in frames.items():
        d = df.copy(); d["none"] = 0.0
        for y, x, lab in [("w", "p_l4", "wages <- prices"), ("p", "w_l4", "prices <- wages")]:
            dd = d.copy(); dd["dens_c"] = dd.dens - dd.dens.mean()
            X = pd.DataFrame({x: dd[x], "x_dens": dd[x] * dd.dens_c, "dens_c": dd.dens_c, "u": dd.u})
            if c == "Pooled":
                X["uk"] = (dd.country == "UK").astype(float); X["x_uk"] = X[x] * X.uk
            res = sm.OLS(dd[y], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
            base.append({"sample": c, "regime_control": "none", "equation": lab,
                         "effect_of_+10pp_density": 10 * res.params["x_dens"], "se_+10pp": 10 * res.bse["x_dens"],
                         "p_density": res.pvalues["x_dens"]})
    b = pd.DataFrame(base)
    b.round(4).to_csv(RES / "union_tests_no_regime.csv", index=False)
    sp = subperiods(dens)
    sp.round(3).to_csv(RES / "union_subperiods.csv", index=False)
    fig(dens)
    pd.set_option("display.width", 220)
    print(b.round(3).to_string(index=False))
    print(t.round(3).to_string(index=False))
    print(sp.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
