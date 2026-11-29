"""Firm-survey inflation expectations: is the wage-price loop showing up in what firms expect?

Data
  UK  Bank of England Decision Maker Panel (DMP), monthly 2017-2026: firms' realised and expected
      own-price growth, realised and expected wage growth, realised and expected unit-cost growth,
      and (from May 2022) CPI inflation expectations 1 and 3 years ahead.
  US  Atlanta Fed Business Inflation Expectations survey (BIE), monthly 2011-2026: realised and
      year-ahead expected unit-cost growth; quarterly 5-10 year unit-cost expectations.
      Cleveland Fed Survey of Firms' Inflation Expectations (SoFIE), quarterly 2018-2026: firms'
      1-year-ahead CPI expectations (and 5-year in October waves).
  Actual CPI inflation: ONS D7BT (UK), FRED CPIAUCSL (US), monthly y/y.

Tests (monthly data, HAC standard errors with 12 lags)
  1. The loop inside firms' plans (UK): expected wage growth on CPI inflation (wages <- prices), and
     expected own-price growth on expected wage growth (prices <- wages); their product.
  2. Do plans become outcomes? Realised own-price / wage growth 12 months later on today's expectation.
  3. Anchoring: sensitivity of firms' short- and long-horizon expectations to actual CPI inflation.

Outputs: results/firm_*.csv, results/firm_summary.json
"""
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from analysis import RES, HERE

RAW = HERE / "data" / "raw"


def _dates(col):
    return pd.to_datetime(col.astype(str), format="%b-%y", errors="coerce")


def dmp():
    x = pd.ExcelFile(RAW / "dmp_monthly.xlsx")
    def sheet(name, cols, start):
        d = pd.read_excel(x, sheet_name=name, header=None).iloc[start:]
        idx = _dates(d[0])
        return pd.DataFrame({k: pd.to_numeric(d[c], errors="coerce").values for k, c in cols.items()}, index=idx).loc[lambda f: f.index.notna()]
    price = sheet("Price growth", {"price_real": 1, "price_exp": 12}, 4)
    wage = sheet("Wage growth", {"wage_real": 1, "wage_exp": 4}, 2)
    cost = sheet("Unit cost growth", {"cost_real": 1, "cost_exp": 4}, 2)
    cpi = sheet("CPI expectations", {"cpi_now": 1, "cpi_1y": 3, "cpi_3y": 5}, 4)
    return price.join([wage, cost, cpi], how="outer").sort_index()


def ons_cpi_yoy():
    df = pd.read_csv(RAW / "d7bt.csv", header=None, names=["d", "v"], dtype=str)
    df = df[df.d.str.match(r"^\d{4} [A-Z]{3}$", na=False)]
    s = pd.Series(df.v.astype(float).values, index=pd.to_datetime(df.d, format="%Y %b"))
    return 100 * (s / s.shift(12) - 1)


def us_cpi_yoy():
    d = pd.read_csv(RAW / "CPIAUCSL.csv", parse_dates=["observation_date"]).set_index("observation_date").CPIAUCSL
    return 100 * (d / d.shift(12) - 1)


def bie():
    d = pd.read_excel(RAW / "bie.xlsx", sheet_name="BIE Survey results", header=None).iloc[3:]
    idx = pd.to_datetime(d[0], errors="coerce").dt.to_period("M").dt.to_timestamp()
    f = pd.DataFrame({"cost_real": pd.to_numeric(d[21], errors="coerce").values,
                      "cost_exp_1y": pd.to_numeric(d[29], errors="coerce").values}, index=idx)
    f = f[f.index.notna()]
    if f.cost_exp_1y.median() < 1:  # stored as fractions
        f = f * 100
    lt = pd.read_excel(RAW / "bie.xlsx", sheet_name="Quarterly - Long-Term Infl Exp", header=None).iloc[3:]
    li = pd.to_datetime(lt[0], errors="coerce").dt.to_period("M").dt.to_timestamp()
    lts = pd.Series(pd.to_numeric(lt[7], errors="coerce").values, index=li).dropna()
    if lts.median() < 1:
        lts = lts * 100
    f["cost_exp_5_10y"] = lts.reindex(f.index)
    return f.groupby(level=0).mean()


def sofie():
    x = pd.ExcelFile(RAW / "sofie.xlsx")
    def q(sh):
        d = pd.read_excel(x, sheet_name=sh, header=None).iloc[5:]
        d = d[pd.to_numeric(d[0], errors="coerce").notna()]
        per = d[0].astype(float).map(lambda v: f"{int(v)}Q{int(round((v - int(v)) * 10))}")
        idx = pd.PeriodIndex(per, freq="Q").to_timestamp(how="end").to_period("M").to_timestamp()
        return pd.Series(pd.to_numeric(d[1], errors="coerce").values, index=idx)
    return pd.DataFrame({"cpi_1y": q("Question_1"), "cpi_5y": q("Question_2C")})


def ols(y, X, lags=12):
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    r = sm.OLS(d.y, sm.add_constant(d.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return r, len(d)


def main():
    out = {}
    uk = dmp()
    uk["cpi"] = ons_cpi_yoy().reindex(uk.index)
    rows = []

    # 1. loop inside UK firms' plans
    r_w, n_w = ols(uk.wage_exp, uk[["cpi"]])
    r_p, n_p = ols(uk.price_exp, uk[["wage_exp"]])
    r_p2, n_p2 = ols(uk.price_exp, uk[["wage_exp", "cpi"]])
    g = r_w.params.cpi * r_p.params.wage_exp
    sg = np.sqrt((r_p.params.wage_exp * r_w.bse.cpi) ** 2 + (r_w.params.cpi * r_p.bse.wage_exp) ** 2)
    rows += [
        {"test": "UK plans: expected wage growth <- CPI inflation", "coef": r_w.params.cpi, "se": r_w.bse.cpi, "n": n_w},
        {"test": "UK plans: expected price growth <- expected wage growth", "coef": r_p.params.wage_exp, "se": r_p.bse.wage_exp, "n": n_p},
        {"test": "UK plans: expected price growth <- expected wage growth (controlling for CPI)", "coef": r_p2.params.wage_exp, "se": r_p2.bse.wage_exp, "n": n_p2},
        {"test": "UK plans: loop gain (product)", "coef": g, "se": sg, "n": min(n_w, n_p)},
    ]
    # same with CPI expectations as the price signal (from 2022)
    r_w1, n_w1 = ols(uk.wage_exp, uk[["cpi_1y"]])
    rows.append({"test": "UK plans: expected wage growth <- firms' 1-year CPI expectation (2022+)", "coef": r_w1.params.cpi_1y, "se": r_w1.bse.cpi_1y, "n": n_w1})
    # (UK expected wage growth is only collected continuously from 2022, so no before/after split)

    # 2. do plans become outcomes? (12 months ahead)
    for real, exp, lab in [("price_real", "price_exp", "price"), ("wage_real", "wage_exp", "wage"), ("cost_real", "cost_exp", "unit cost")]:
        r, n = ols(uk[real].shift(-12), uk[[exp]])
        rows.append({"test": f"UK outcomes: realised {lab} growth in 12 months <- expected now", "coef": r.params[exp], "se": r.bse[exp], "n": n,
                     "r2": r.rsquared})

    # 3. anchoring, UK firms' CPI expectations (2022+)
    for h in ["cpi_1y", "cpi_3y"]:
        r, n = ols(uk[h], uk[["cpi"]])
        rows.append({"test": f"UK anchoring: firms' {h} expectation <- actual CPI (2022+)", "coef": r.params.cpi, "se": r.bse.cpi, "n": n,
                     "mean": uk[h].mean(), "latest": uk[h].dropna().iloc[-1]})

    # US
    us = bie()
    us["cpi"] = us_cpi_yoy().reindex(us.index)
    so = sofie()
    so["cpi"] = us_cpi_yoy().reindex(so.index)
    for h, lab in [("cost_exp_1y", "BIE 1-year unit-cost expectation"), ("cost_exp_5_10y", "BIE 5-10-year unit-cost expectation")]:
        r, n = ols(us[h], us[["cpi"]])
        rows.append({"test": f"US anchoring: {lab} <- actual CPI (2011+)", "coef": r.params.cpi, "se": r.bse.cpi, "n": n,
                     "mean": us[h].mean(), "latest": us[h].dropna().iloc[-1], "max": us[h].max()})
    r, n = ols(so.cpi_1y, so[["cpi"]], lags=4)
    rows.append({"test": "US anchoring: SoFIE firms' 1-year CPI expectation <- actual CPI (2018+)", "coef": r.params.cpi, "se": r.bse.cpi, "n": n,
                 "mean": so.cpi_1y.mean(), "latest": so.cpi_1y.dropna().iloc[-1], "max": so.cpi_1y.max()})
    rows.append({"test": "US: SoFIE firms' 5-year CPI expectation (October waves)", "coef": np.nan, "se": np.nan, "n": int(so.cpi_5y.notna().sum()),
                 "mean": so.cpi_5y.mean(), "latest": so.cpi_5y.dropna().iloc[-1], "max": so.cpi_5y.max()})
    r, n = ols(us.cost_real.shift(-12), us[["cost_exp_1y"]])
    rows.append({"test": "US outcomes: realised unit-cost growth in 12 months <- expected now (BIE)", "coef": r.params.cost_exp_1y, "se": r.bse.cost_exp_1y, "n": n, "r2": r.rsquared})

    t = pd.DataFrame(rows)
    t.round(3).to_csv(RES / "firm_tests.csv", index=False)
    # series for charts (quarterly averages)
    ukq = uk.resample("QS").mean().loc["2017":]
    usq = us.resample("QS").mean().loc["2011":]
    soq = so.resample("QS").mean()
    ukq.round(2).to_csv(RES / "firm_series_UK.csv")
    usq.join(soq[["cpi_1y", "cpi_5y"]], how="outer").round(2).to_csv(RES / "firm_series_US.csv")
    pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 90)
    print(t.round(3).to_string(index=False))
    print(ukq[["price_exp", "wage_exp", "cost_exp", "cpi_1y", "cpi_3y", "cpi"]].loc["2021":].round(1).to_string())
    print(usq[["cost_exp_1y", "cost_exp_5_10y", "cpi"]].loc["2020":].iloc[::2].round(2).to_string())
    print(soq.loc["2021":].round(1).to_string())


if __name__ == "__main__":
    main()
