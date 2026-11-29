"""Did the earlier credibility gains (before formal inflation targets) break the loop?

Almost every country gained credibility between 1975 and 1990, so a difference-in-differences has
almost no clean controls. This test uses the *timing* instead: countries gained credibility at
different dates. If credibility weakened the loop, each country's loop should break near its own
credibility date, not at a common date, and not at its later inflation-targeting date.

Credibility dates
  Narrative (main):
    USA 1979Q4 Volcker's new operating procedures      GBR 1980Q1 Medium-Term Financial Strategy
    DEU 1975Q1 Bundesbank monetary targeting           FRA 1983Q1 'tournant de la rigueur', franc fort
    ITA 1981Q3 Bank of Italy 'divorce' from Treasury   BEL 1982Q1 devaluation and stabilisation plan
    NLD 1983Q1 guilder tied to the D-mark              DNK 1982Q4 fixed exchange-rate policy
    JPN 1975Q3 Bank of Japan money-supply focus        CAN 1988Q1 Crow's price-stability commitment
    NOR 1986Q2 fixed-rate policy after devaluation     SWE 1992Q4, FIN 1992Q3 (no earlier credible
                                                       regime: the float and inflation target)
  Data-driven: the start of each country's largest disinflation, 1973-1995 (Ball 1994: peak of trend
  inflation, a centred 9-quarter average, followed by the biggest fall to the next trough).

Break dates
  For each country, 1962-2007: the quarter tau (15% trimming) that maximises the joint F statistic
  for a change in both pass-through coefficients (wages <- last year's inflation, prices <- last
  year's wage growth, each with unemployment) - an Andrews/Quandt sup-F search - among the dates at
  which the implied loop gain falls. (Unrestricted, the search often picks the loop's onset in the
  early 1970s instead of its end.) Loop gains before and after the break come from the same model.

Alignment tests
  Mean absolute distance (years) between estimated breaks and: narrative credibility dates;
  data-driven disinflation dates; inflation-targeting dates; and the best single common date.
  Permutation p-value: shuffle the credibility dates across countries 20,000 times.

Outputs: results/cred_*.csv, results/cred_summary.json
"""
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from analysis import indexation, RES
from panel_test import load_panel

RNG = np.random.default_rng(1979)
NARR = {"USA": "1979-10-01", "GBR": "1980-01-01", "DEU": "1975-01-01", "FRA": "1983-01-01", "ITA": "1981-07-01",
        "BEL": "1982-01-01", "NLD": "1983-01-01", "DNK": "1982-10-01", "JPN": "1975-07-01", "CAN": "1988-01-01",
        "NOR": "1986-04-01", "SWE": "1992-10-01", "FIN": "1992-07-01"}
LABEL = {"USA": "Volcker’s new operating procedures", "GBR": "Medium-Term Financial Strategy", "DEU": "Bundesbank monetary targeting",
         "FRA": "Tournant de la rigueur / franc fort", "ITA": "Bank of Italy ‘divorce’ from Treasury", "BEL": "Devaluation and stabilisation plan",
         "NLD": "Guilder tied to the D-mark", "DNK": "Fixed exchange-rate policy", "JPN": "Bank of Japan money-supply focus",
         "CAN": "Crow’s price-stability commitment", "NOR": "Fixed-rate policy after devaluation", "SWE": "Float and inflation target",
         "FIN": "Float and inflation target"}
IT = {"CAN": "1991-01-01", "GBR": "1992-10-01", "SWE": "1993-01-01", "FIN": "1993-01-01", "NOR": "2001-01-01",
      "BEL": "1999-01-01", "DEU": "1999-01-01", "FRA": "1999-01-01", "ITA": "1999-01-01", "NLD": "1999-01-01",
      "USA": "2012-01-01", "JPN": "2013-01-01", "DNK": None}


def yrs(t):
    t = pd.Timestamp(t)
    return t.year + (t.month - 1) / 12


def disinflation_start(d, a="1973", b="1995"):
    trend = d.p_yoy.rolling(9, center=True).mean().loc["1970":"1998"]
    best, best_fall = None, -np.inf
    tr = trend.dropna()
    for i in range(4, len(tr) - 4):
        t = tr.index[i]
        if not (pd.Timestamp(a) <= t <= pd.Timestamp(b)):
            continue
        if tr.iloc[i] == tr.iloc[i - 4:i + 5].max():          # local peak
            after = tr.iloc[i:i + 40]
            fall = tr.iloc[i] - after.min()
            if fall > best_fall:
                best, best_fall = t, fall
    return best, best_fall


def sup_f(d, a="1962", b="2007", trim=0.15):
    """sup-F search for the quarter at which both pass-through coefficients change, restricted to
    breaks where the implied loop gain falls (we are dating the end of the loop, not its onset)."""
    s = d.loc[a:b]
    f = pd.DataFrame({"w": s.w_yoy, "p": s.p_yoy, "pl": s.p_yoy.shift(4), "wl": s.w_yoy.shift(4), "u": s.u.shift(1)}).dropna()
    n = len(f); lo, hi = int(n * trim), int(n * (1 - trim))
    def eq(y, x, post):
        X0 = sm.add_constant(f[[x, "u"]])
        X1 = X0.copy(); X1["post"] = post; X1["x_post"] = f[x] * post
        r0 = sm.OLS(f[y], X0).fit(); r1 = sm.OLS(f[y], X1).fit()
        F = ((r0.ssr - r1.ssr) / 2) / (r1.ssr / (n - X1.shape[1]))
        return F, r1.params[x], r1.params[x] + r1.params["x_post"]
    Fs, Fall, gp = [], [], []
    for i in range(lo, hi):
        post = (np.arange(n) >= i).astype(float)
        Fw, bw0, bw1 = eq("w", "pl", post); Fp, bp0, bp1 = eq("p", "wl", post)
        Fall.append(Fw + Fp)
        g0, g1 = bw0 * bp0, bw1 * bp1
        gp.append((g0, g1))
        Fs.append(Fw + Fp if g1 < g0 else -np.inf)
    Fs = np.array(Fs)
    if not np.isfinite(Fs).any():
        return pd.NaT, np.nan, np.nan, np.nan, pd.Series(Fall, index=f.index[lo:hi])
    k = int(Fs.argmax())
    tau = f.index[lo + k]
    return tau, float(Fs[k]), gp[k][0], gp[k][1], pd.Series(Fall, index=f.index[lo:hi])


def main():
    P = load_panel()
    rows, profiles = [], {}
    for c, d in P.items():
        tau, F, gpre, gpost, prof = sup_f(d)
        dis, fall = disinflation_start(d)
        profiles[c] = prof
        rows.append({"country": c, "break": tau, "supF": F, "gain_before_break": gpre, "gain_after_break": gpost,
                     "credibility_event": LABEL[c], "credibility_date": pd.Timestamp(NARR[c]),
                     "disinflation_start": dis, "disinflation_size": fall,
                     "it_date": pd.Timestamp(IT[c]) if IT[c] else pd.NaT})
    T = pd.DataFrame(rows)
    T["b"] = T["break"].map(yrs); T["cred"] = T.credibility_date.map(yrs); T["dis"] = T.disinflation_start.map(yrs)
    T["it"] = T.it_date.map(lambda t: yrs(t) if pd.notna(t) else np.nan)
    T["gap_cred"] = T.b - T.cred; T["gap_dis"] = T.b - T.dis; T["gap_it"] = T.b - T.it

    S = {}
    obs = T.gap_cred.abs().mean()
    perm = []
    cred = T.cred.values
    for _ in range(20000):
        perm.append(np.abs(T.b.values - RNG.permutation(cred)).mean())
    perm = np.array(perm)
    S["mean_abs_gap_years"] = {"narrative_credibility": float(obs), "disinflation_start": float(T.gap_dis.abs().mean()),
                               "inflation_targeting": float(T.gap_it.abs().mean()),
                               "inflation_targeting_n": int(T.gap_it.notna().sum())}
    grid = np.arange(1970, 2000.01, 0.25)
    common = [(g, np.abs(T.b - g).mean()) for g in grid]
    g_best = min(common, key=lambda x: x[1])
    S["best_common_date"] = {"year": float(g_best[0]), "mean_abs_gap": float(g_best[1])}
    S["permutation_p_narrative"] = float((perm <= obs).mean())
    obs_dis = T.gap_dis.abs().mean()
    perm_d = np.array([np.abs(T.b.values - RNG.permutation(T.dis.values)).mean() for _ in range(20000)])
    S["permutation_p_disinflation"] = float((perm_d <= obs_dis).mean())
    # breaks before vs after IT: share of countries whose break precedes IT adoption
    m = T.it.notna()
    S["share_breaks_before_it"] = float((T.b[m] < T.it[m]).mean())
    S["share_breaks_within_3y_of_credibility"] = float((T.gap_cred.abs() <= 3).mean())
    S["median_signed_gap_cred"] = float(T.gap_cred.median())
    S["gain_before_after_break_median"] = [float(T.gain_before_break.median()), float(T.gain_after_break.median())]
    S["share_gain_falls_at_break"] = float((T.gain_after_break < T.gain_before_break).mean())
    rob = {}
    for lab, m in [("all", T.country.notna()), ("without Sweden and Finland", ~T.country.isin(["SWE", "FIN"])),
                   ("clear breaks (sup-F >= 30)", T.supF >= 30), ("material loop before break (gain >= 0.25)", T.gain_before_break >= 0.25)]:
        t = T[m]; o = (t.b - t.cred).abs().mean()
        pr = np.array([np.abs(t.b.values - RNG.permutation(t.cred.values)).mean() for _ in range(20000)])
        rob[lab] = {"n": int(len(t)), "mean_abs_gap": float(o), "p": float((pr <= o).mean()), "median_signed_gap": float((t.b - t.cred).median())}
    S["robustness"] = rob
    out = T[["country", "break", "supF", "gain_before_break", "gain_after_break", "credibility_event", "credibility_date",
             "gap_cred", "disinflation_start", "disinflation_size", "gap_dis", "it_date", "gap_it"]]
    out.round(3).to_csv(RES / "cred_breaks.csv", index=False)
    pd.DataFrame(profiles).round(3).to_csv(RES / "cred_supf_profiles.csv")
    json.dump(S, open(RES / "cred_summary.json", "w"), indent=1, default=float)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 40)
    print(out.round(2).to_string(index=False))
    print(json.dumps(S, indent=1, default=float))


if __name__ == "__main__":
    main()
