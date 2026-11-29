"""Did inflation targeting weaken the wage-price loop? A stacked difference-in-differences.

Treatment: adoption of an explicit inflation target (or, for euro members, the ECB's quantitative
definition of price stability from 1999Q1).
  Canada 1991Q1, UK 1992Q4, Sweden 1993Q1, Finland 1993Q1, Norway 2001Q1,
  Belgium/Germany/France/Italy/Netherlands 1999Q1 (ECB), US 2012Q1, Japan 2013Q1, Denmark never (peg).
Clean controls: for each adopter, the countries that had not adopted by the end of its post-window.
With 10-year windows around 1991-2001 adoptions, these are the US, Japan and Denmark.

Outcome: the loop gain in a 10-year window before adoption (40 quarters ending the quarter before)
and a 10-year window after (starting a year after adoption, to skip the transition), using
  (a) one-year-ahead indexation coefficients (as in Figures 2 and 10), the stable measure;
  (b) ADL(2) long-run multipliers (robustness, noisier in 40-quarter windows).
Data: the 13-country OECD panel (manufacturing hourly earnings, CPI, unemployment) from panel_test.py.

DiD for adopter i = (gain_i,post - gain_i,pre) - mean over clean controls of the same calendar change.
Inference: bootstrap over adopters; randomisation inference (adoption dates reassigned at random
among all countries, 1985-2005); placebo test with every date moved 10 years earlier; leave-one-out.
Event-study profile: 8-year rolling windows centred k years from adoption, adopters minus controls.
Japan's deflationary 2000s give extreme wage coefficients (tiny CPI variance), so the components are
also shown with Japan dropped from the controls.
Robustness: explicit national targeters only (Canada, UK, Sweden, Finland, Norway); dropping Germany
(already a credible low-inflation central bank).

Outputs: results/it_*.csv, results/it_summary.json
"""
import json

import numpy as np
import pandas as pd

from analysis import indexation, passthrough, RES
from panel_test import load_panel, NAMES

RNG = np.random.default_rng(1992)
ADOPT = {"CAN": "1991-01-01", "GBR": "1992-10-01", "SWE": "1993-01-01", "FIN": "1993-01-01", "NOR": "2001-01-01",
         "BEL": "1999-01-01", "DEU": "1999-01-01", "FRA": "1999-01-01", "ITA": "1999-01-01", "NLD": "1999-01-01",
         "USA": "2012-01-01", "JPN": "2013-01-01", "DNK": None}
NATIONAL = ["CAN", "GBR", "SWE", "FIN", "NOR"]
EARLY = [c for c, d in ADOPT.items() if d and d < "2005"]


def gain_window(d, a, b, method="index"):
    s = d.loc[a:b]
    try:
        if method == "index":
            t = s[["w_yoy", "p_yoy", "u"]].dropna()
            if len(t) < 28:
                return np.nan, np.nan, np.nan
            bw, bp = indexation(t, "w_yoy", "p_yoy"), indexation(t, "p_yoy", "w_yoy")
        else:
            t = s[["dw", "dp", "u"]].dropna()
            if len(t) < 30:
                return np.nan, np.nan, np.nan
            bw, bp = passthrough(t, "dw", "dp", lags=2), passthrough(t, "dp", "dw", lags=2)
            bw, bp = np.clip(bw, -3, 3), np.clip(bp, -3, 3)
        return bw * bp, bw, bp
    except Exception:
        return np.nan, np.nan, np.nan


def windows(t0, pre=40, gap=4, post=40):
    t0 = pd.Timestamp(t0)
    return ((t0 - pd.DateOffset(months=3 * pre), t0 - pd.DateOffset(months=3)),
            (t0 + pd.DateOffset(months=3 * gap), t0 + pd.DateOffset(months=3 * (gap + post) - 3)))


def did(P, adopt, treated, method="index", component=0, exclude_controls=()):
    """component 0 = gain, 1 = wages<-prices, 2 = prices<-wages"""
    rows = []
    for c in treated:
        t0 = adopt[c]
        (a0, b0), (a1, b1) = windows(t0)
        controls = [k for k, d in adopt.items() if k != c and k not in exclude_controls and (d is None or pd.Timestamp(d) > b1)]
        gi = [gain_window(P[c], a0, b0, method)[component], gain_window(P[c], a1, b1, method)[component]]
        gc = [(gain_window(P[k], a0, b0, method)[component], gain_window(P[k], a1, b1, method)[component]) for k in controls]
        gc = [x for x in gc if np.isfinite(x[0]) and np.isfinite(x[1])]
        if not np.all(np.isfinite(gi)) or not gc:
            continue
        dc = np.mean([x[1] - x[0] for x in gc])
        rows.append({"country": c, "adopted": t0[:4], "pre": gi[0], "post": gi[1], "change": gi[1] - gi[0],
                     "control_change": dc, "did": gi[1] - gi[0] - dc, "controls": ",".join(k for k in controls),
                     "infl_sd_pre": P[c].p_yoy.loc[a0:b0].std(), "infl_sd_post": P[c].p_yoy.loc[a1:b1].std()})
    return pd.DataFrame(rows)


def summarise(t, B=4999):
    v = t["did"].values
    bs = [RNG.choice(v, len(v)).mean() for _ in range(B)]
    return {"att": float(v.mean()), "median": float(np.median(v)), "ci90": list(np.percentile(bs, [5, 95])),
            "share_negative": float((v < 0).mean()), "n": int(len(v))}


def randomisation(P, observed, treated_n, method="index", R=199):
    """Reassign adoption dates at random (uniform 1985Q1-2005Q4) to a random set of countries of the same
    size; all others are controls. p = share of placebo ATTs at least as negative as the observed one."""
    qs = pd.date_range("1985-01-01", "2005-10-01", freq="QS")
    countries = list(P)
    out = []
    for _ in range(R):
        tr = list(RNG.choice(countries, treated_n, replace=False))
        fake = {c: (str(pd.Timestamp(RNG.choice(qs)).date()) if c in tr else None) for c in countries}
        t = did(P, fake, tr, method)
        if len(t) >= 3:
            out.append(t["did"].mean())
    out = np.array(out)
    return float((out <= observed).mean()), out


def event_profile(P, adopt, treated, K=10, half=16):
    """8-year windows centred k years from adoption: adopter gain minus clean-control gain, same window."""
    rows = []
    for c in treated:
        t0 = pd.Timestamp(adopt[c])
        end_post = t0 + pd.DateOffset(years=K + 4)
        controls = [k for k, d in adopt.items() if k != c and (d is None or pd.Timestamp(d) > end_post)]
        for k in range(-K, K + 1):
            mid = t0 + pd.DateOffset(years=k)
            a, b = mid - pd.DateOffset(months=3 * half), mid + pd.DateOffset(months=3 * half - 3)
            gi = gain_window(P[c], a, b)[0]
            gc = [gain_window(P[x], a, b)[0] for x in controls]
            gc = [g for g in gc if np.isfinite(g)]
            if np.isfinite(gi) and gc:
                rows.append({"country": c, "k": k, "gap": gi - np.mean(gc), "own": gi, "controls": np.mean(gc)})
    t = pd.DataFrame(rows)
    prof = t.groupby("k").agg(gap=("gap", "mean"), own=("own", "mean"), controls=("controls", "mean"), n=("gap", "size"))
    # bootstrap band over countries
    lo, hi = [], []
    for k, g in t.groupby("k"):
        bs = [RNG.choice(g.gap.values, len(g)).mean() for _ in range(1999)]
        lo.append(np.percentile(bs, 5)); hi.append(np.percentile(bs, 95))
    prof["lo90"], prof["hi90"] = lo, hi
    return prof.reset_index()


def main():
    P = load_panel()
    S = {}
    pd.set_option("display.width", 220)

    main_t = did(P, ADOPT, EARLY)
    main_t.round(3).to_csv(RES / "it_did_countries.csv", index=False)
    S["main"] = summarise(main_t)
    print(main_t.round(2).to_string(index=False))
    print("MAIN (indexation gain):", {k: (np.round(v, 3) if not isinstance(v, int) else v) for k, v in S["main"].items()})

    p_ri, dist = randomisation(P, S["main"]["att"], len(EARLY))
    S["main"]["randomisation_p"] = p_ri
    print("randomisation p:", round(p_ri, 3), "placebo ATT pct 5/50/95:", np.round(np.percentile(dist, [5, 50, 95]), 3))

    for comp, lab in [(1, "wages_from_prices"), (2, "prices_from_wages")]:
        t = did(P, ADOPT, EARLY, component=comp)
        S[lab] = summarise(t)
        print(lab, {k: np.round(v, 3) for k, v in S[lab].items()})

    t = did(P, ADOPT, EARLY, method="adl")
    S["adl"] = summarise(t); t.round(3).to_csv(RES / "it_did_countries_adl.csv", index=False)
    print("ADL(2) long-run gain:", {k: np.round(v, 3) for k, v in S["adl"].items()})

    for comp, lab in [(0, "gain"), (1, "wages_from_prices"), (2, "prices_from_wages")]:
        t = did(P, ADOPT, EARLY, component=comp, exclude_controls=("JPN",))
        S[f"{lab}_controls_ex_japan"] = summarise(t)
        print(lab, "controls without Japan:", {k: np.round(v, 3) for k, v in S[f"{lab}_controls_ex_japan"].items()})
    t = did(P, ADOPT, NATIONAL)
    S["national_only"] = summarise(t)
    print("national targeters only:", {k: np.round(v, 3) for k, v in S["national_only"].items()})
    t = did(P, ADOPT, [c for c in EARLY if c != "DEU"])
    S["without_germany"] = summarise(t)
    print("without Germany:", {k: np.round(v, 3) for k, v in S["without_germany"].items()})

    # placebo: every adoption date 10 years earlier (both windows end before true adoption)
    fake = {c: (str((pd.Timestamp(d) - pd.DateOffset(years=10)).date()) if d else None) for c, d in ADOPT.items()}
    # controls for the placebo must also be judged on the shifted dates
    t = did(P, fake, EARLY)
    S["placebo_10y_earlier"] = summarise(t) if len(t) else {}
    print("placebo (dates -10y):", {k: np.round(v, 3) for k, v in S["placebo_10y_earlier"].items()})

    loo = []
    for c in EARLY:
        t = main_t[main_t.country != c]
        loo.append({"dropped": c, "att": t["did"].mean()})
    S["leave_one_out"] = loo
    print("leave-one-out ATT range:", round(min(x["att"] for x in loo), 3), round(max(x["att"] for x in loo), 3))

    vol = main_t[["infl_sd_pre", "infl_sd_post"]].mean()
    S["inflation_sd"] = {"pre": float(vol.infl_sd_pre), "post": float(vol.infl_sd_post)}
    print("avg inflation s.d. pre/post:", vol.round(2).to_dict())

    prof = event_profile(P, ADOPT, EARLY)
    prof.round(3).to_csv(RES / "it_event_profile.csv", index=False)
    print(prof.round(2).to_string(index=False))
    S["event_profile"] = prof.round(4).to_dict(orient="records")

    json.dump(S, open(RES / "it_summary.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
