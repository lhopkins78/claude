"""Monetary policy, wage-price controls and inflation expectations: how they relate to the wage-price loop.

Tests
  A. Policy stance: real policy rate (policy rate minus y/y CPI inflation) by era.
  B. Policy rule by era: i_t = c + rho*i_{t-1} + b_pi*pi_t + b_u*u_t; long-run response
     phi_pi = b_pi/(1-rho). The Taylor principle needs phi_pi > 1 (real rates rise when inflation rises).
  C. Horse race: does wage (price) pass-through vary with the lagged real policy rate, with union
     density, or both? Pooled US+UK indexation regressions with country effects, HAC SEs.
  D. Expectations
     (i) anchoring: sensitivity of long-term expectations to actual inflation, by period;
     (ii) wage formation: does wage growth follow expected inflation or past inflation, by regime?
  E. Wage-price controls / incomes policies: wage growth and inflation before, during and after.

Data
  US policy rate: FEDFUNDS (1954+). UK: Bank Rate, BoE BOERUKM to 1974 and IADB IUMABEDR from 1975.
  US expectations: Michigan 1-year (MICH, 1978+), Cleveland Fed 10-year (EXPINF10YR, 1982+).
  UK expectations: BoE Millennium Q7 spliced composite, 1-year (1965+) and 5-10 years (1985+), to 2016.

Outputs: results/policy_*.csv, results/policy_summary.json
"""
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from analysis import load, RES, HERE
from union_test import density

RAW = HERE / "data" / "raw"


def monthly_fred(sid):
    d = pd.read_csv(RAW / f"{sid}.csv", parse_dates=["observation_date"]).set_index("observation_date")[sid]
    return pd.to_numeric(d, errors="coerce").resample("QS").mean()


def uk_bank_rate():
    old = monthly_fred("BOERUKM").loc[:"1974-12-31"]
    new = pd.read_csv(RAW / "bankrate.csv")
    new.index = pd.to_datetime(new.DATE, format="%d %b %Y")
    new = new.IUMABEDR.resample("QS").mean()
    return pd.concat([old, new])


def uk_expectations():
    df = pd.read_excel(RAW / "boe_millennium.xlsx", sheet_name="Q7. Qrtly inflation expectation", header=None)
    df[0] = pd.to_numeric(df[0], errors="coerce").ffill()
    df = df[df[1].astype(str).str.match(r"^Q\d$") & df[0].notna()]
    idx = pd.PeriodIndex([f"{int(y)}{q}" for y, q in zip(df[0], df[1])], freq="Q").to_timestamp()
    return (pd.Series(pd.to_numeric(df[20], errors="coerce").values, index=idx),
            pd.Series(pd.to_numeric(df[21], errors="coerce").values, index=idx))


def panel():
    dens = density()
    us, uk = load("US"), load("UK")
    us["i"] = monthly_fred("FEDFUNDS")
    uk["i"] = uk_bank_rate()
    us["e1"] = monthly_fred("MICH")
    us["elong"] = monthly_fred("EXPINF10YR")
    uk["e1"], uk["elong"] = uk_expectations()
    for c, d in [("US", us), ("UK", uk)]:
        d["real"] = d.i - d.p_yoy
        d["dens"] = dens[c].reindex(d.index)
    return {"US": us, "UK": uk}


ERAS = {
    "US": [("1955-1979Q2 (pre-Volcker)", "1955", "1979-04-01"), ("1979Q3-2007 (Volcker-Greenspan)", "1979-07-01", "2007"),
           ("2008-2026 (incl. zero lower bound)", "2008", "2026")],
    "UK": [("1955-1979 (pre-MTFS)", "1955", "1979"), ("1980-1992Q3 (MTFS, ERM)", "1980", "1992-07-01"),
           ("1992Q4-2007 (inflation targeting)", "1992-10-01", "2007"), ("2008-2026 (incl. effective lower bound)", "2008", "2026")],
}


def stance(d):
    rows = []
    for c, eras in ERAS.items():
        for name, a, b in eras:
            s = d[c].loc[a:b]
            rows.append({"country": c, "era": name, "avg_policy_rate": s.i.mean(), "avg_inflation": s.p_yoy.mean(),
                         "avg_real_rate": s.real.mean(), "share_quarters_real_rate_negative": (s.real < 0).mean()})
    return pd.DataFrame(rows)


def policy_rule(d):
    rows = []
    for c, eras in ERAS.items():
        for name, a, b in eras:
            s = d[c].loc[a:b]
            X = pd.DataFrame({"i_l1": s.i.shift(1), "pi": s.p_yoy, "u": s.u})
            data = pd.concat([s.i.rename("i"), X], axis=1).dropna()
            res = sm.OLS(data.i, sm.add_constant(data.drop(columns="i"))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
            rho, bp = res.params["i_l1"], res.params["pi"]
            phi = bp / (1 - rho)
            g = np.zeros(len(res.params)); names = list(res.params.index)
            g[names.index("pi")] = 1 / (1 - rho); g[names.index("i_l1")] = bp / (1 - rho) ** 2
            se = float(np.sqrt(g @ res.cov_params().values @ g))
            rows.append({"country": c, "era": name, "smoothing_rho": rho, "long_run_inflation_response": phi, "se": se,
                         "p_phi_gt_1": float(1 - __import__("scipy.stats").stats.norm.cdf((phi - 1) / se)) if se > 0 else np.nan,
                         "n": int(res.nobs)})
    return pd.DataFrame(rows)


def horse_race(d):
    """Pooled indexation regressions: pass-through interacted with lagged real rate (2-year average,
    lagged a year) and/or union density, each centred and scaled to one standard deviation."""
    frames = []
    for c in ["US", "UK"]:
        s = d[c]
        f = pd.DataFrame({"w": s.w_yoy, "p": s.p_yoy, "p_l4": s.p_yoy.shift(4), "w_l4": s.w_yoy.shift(4),
                          "u": s.u.shift(1), "real": s.real.rolling(8).mean().shift(4), "dens": s.dens,
                          "uk": float(c == "UK")}, index=s.index).loc["1961":"2026"].dropna()
        frames.append(f)
    f = pd.concat(frames)
    for v in ["real", "dens"]:
        f[v + "_z"] = (f[v] - f[v].mean()) / f[v].std()
    rows = []
    for y, x, lab in [("w", "p_l4", "wages <- prices"), ("p", "w_l4", "prices <- wages")]:
        for spec in [["real_z"], ["dens_z"], ["real_z", "dens_z"]]:
            X = pd.DataFrame({x: f[x], "u": f.u, "uk": f.uk, "x_uk": f[x] * f.uk})
            for v in spec:
                X[v] = f[v]
                X["x_" + v] = f[x] * f[v]
            res = sm.OLS(f[y], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
            row = {"equation": lab, "spec": " + ".join(spec)}
            for v in ["real_z", "dens_z"]:
                if v in spec:
                    row[f"{v}_effect_per_1sd"] = res.params["x_" + v]
                    row[f"{v}_p"] = res.pvalues["x_" + v]
            rows.append(row)
    sd = {"real_rate_sd_pp": float(f.real.std()), "density_sd_pp": float(f.dens.std())}
    return pd.DataFrame(rows), sd


def anchoring(d):
    """Beta of long-term (and 1-year) expectations on actual y/y inflation, by period."""
    rows = []
    spec = {"US": [("1982-1999", "1982", "1999"), ("2000-2019", "2000", "2019"), ("2020-2026", "2020", "2026")],
            "UK": [("1985-1992", "1985", "1992"), ("1993-2007", "1993", "2007"), ("2008-2016", "2008", "2016")]}
    for c, periods in spec.items():
        for name, a, b in periods:
            s = d[c].loc[a:b, ["elong", "e1", "p_yoy"]]
            row = {"country": c, "period": name}
            for e in ["elong", "e1"]:
                t = s[[e, "p_yoy"]].dropna()
                if len(t) > 8:
                    r = sm.OLS(t[e], sm.add_constant(t.p_yoy)).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
                    row[f"{e}_beta"] = r.params["p_yoy"]
                    row[f"{e}_se"] = r.bse["p_yoy"]
                    row[f"{e}_mean"] = t[e].mean()
            rows.append(row)
    return pd.DataFrame(rows)


def wage_formation(d):
    """w_t = a + b*E[pi next year]_t + c*pi_{t-1} (y/y, last quarter) + d*u_t: forward vs backward-looking pay."""
    rows = []
    spec = {"US": [("1978-1990", "1978", "1990"), ("1991-2019", "1991", "2019"), ("1978-2026", "1978", "2026")],
            "UK": [("1965-1982", "1965", "1982"), ("1983-2016", "1983", "2016")]}
    for c, periods in spec.items():
        for name, a, b in periods:
            s = d[c].loc[a:b]
            t = pd.DataFrame({"w": s.w_yoy, "e1": s.e1, "past": s.p_yoy.shift(1), "u": s.u}).dropna()
            r = sm.OLS(t.w, sm.add_constant(t[["e1", "past", "u"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
            rows.append({"country": c, "period": name, "expected_inflation": r.params.e1, "expected_p": r.pvalues.e1,
                         "past_inflation": r.params.past, "past_p": r.pvalues.past, "n": int(r.nobs)})
    return pd.DataFrame(rows)


CONTROLS = {
    "US": [("Kennedy-Johnson wage-price guideposts (voluntary)", "1962-01-01", "1966-10-01"),
           ("Nixon controls: freeze, Phases I-IV", "1971-07-01", "1974-01-01"),
           ("Carter pay and price guidelines (voluntary)", "1978-10-01", "1980-10-01")],
    "UK": [("Wilson prices and incomes policy: freeze, then ceilings", "1966-07-01", "1969-10-01"),
           ("Heath Stages I-III (Stage III with threshold indexation)", "1972-10-01", "1974-04-01"),
           ("Social Contract: £6 limit, then 4.5%, 10%, 5% norms", "1975-07-01", "1979-01-01")],
}


def controls(d):
    rows = []
    for c, items in CONTROLS.items():
        s = d[c]
        for name, a, b in items:
            a, b = pd.Timestamp(a), pd.Timestamp(b)
            before = s.loc[a - pd.DateOffset(months=12): a - pd.DateOffset(months=3)]
            during = s.loc[a:b]
            after = s.loc[b + pd.DateOffset(months=3): b + pd.DateOffset(months=12)]
            after8 = s.loc[b + pd.DateOffset(months=3): b + pd.DateOffset(months=24)]
            q = lambda t: f"{t.year}Q{(t.month - 1) // 3 + 1}"
            rows.append({"country": c, "policy": name, "period": f"{q(a)}-{q(b)}",
                         "wage_before": before.w_yoy.mean(), "wage_during": during.w_yoy.mean(),
                         "wage_end": s.w_yoy.loc[b], "wage_after_4q": after.w_yoy.mean(), "wage_peak_8q_after": after8.w_yoy.max(),
                         "infl_before": before.p_yoy.mean(), "infl_during": during.p_yoy.mean(),
                         "infl_end": s.p_yoy.loc[b], "infl_after_4q": after.p_yoy.mean(), "infl_peak_8q_after": after8.p_yoy.max(),
                         "real_rate_during": during.real.mean()})
    return pd.DataFrame(rows)


def main():
    d = panel()
    st, pr, an, wf, ct = stance(d), policy_rule(d), anchoring(d), wage_formation(d), controls(d)
    hr, sd = horse_race(d)
    for name, t in [("stance", st), ("rule", pr), ("horse_race", hr), ("anchoring", an), ("wage_formation", wf), ("controls", ct)]:
        t.round(3).to_csv(RES / f"policy_{name}.csv", index=False)
    # quarterly series for charts
    for c in ["US", "UK"]:
        d[c][["i", "p_yoy", "real", "e1", "elong", "w_yoy"]].loc["1955":].round(2).to_csv(RES / f"policy_series_{c}.csv")
    json.dump({"horse_race_sd": sd}, open(RES / "policy_summary.json", "w"), indent=1)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    for t in [st, pr, hr, an, wf, ct]:
        print(t.round(2).to_string(index=False)); print()
    print(sd)


if __name__ == "__main__":
    main()
