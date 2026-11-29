"""Revisions requested by the simulated referees (see referee_report.md): items 2, 3 and 7.

Revision 2: valid joint inference for the loop gain
  The two ADL equations are estimated on the same sample and their uncertainty is assessed jointly.
  Headline intervals come from a bias-corrected VAR bootstrap (bootstrap-after-bootstrap, Kilian 1998):
  a VAR(L) in (u, wage growth, price inflation) is fitted to each era, its small-sample bias is
  corrected, artificial histories are simulated from it, and both ADL equations are re-estimated on
  each history. This keeps the cross-equation dependence and the persistence that make the delta
  method unreliable. The largest root of the bias-corrected VAR is reported as a system measure.

Revision 3: one measurement framework and a specification curve
  US prices: CPI, PCE deflator, CPI excluding shelter (removes the pre-1983 mortgage-interest problem).
  US wages:  compensation per hour, unit labour costs, average hourly earnings of production workers.
  UK prices: CPI, consumption deflator (to 2016), RPIX (RPI excluding mortgage interest; from 1987 only).  UK wages: AWE, manufacturing hourly earnings.
  Lags 2/4/6; with and without controls; 1955(60)-1982 and 1983-2019.
  Panel: economy-wide compensation per employee (OECD Economic Outlook, annual) as a check on the
  manufacturing-wage panel; mean-group loop gains.

Revision 7: controls and state dependence
  Oil prices (WTI, in sterling for the UK), US import deflator, sterling depreciation, UK VAT changes,
  incomes-policy and decontrol dummies. Slack: unemployment gap (US: CBO natural rate; UK: HP trend).
  State dependence: loop gains estimated separately for tight (gap < 0) and slack quarters.

Outputs: results/rev_*.csv, results/rev_summary.json
"""
import json
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.filters.hp_filter import hpfilter

from analysis import load, RES, HERE

warnings.filterwarnings("ignore")
RAW = HERE / "data" / "raw"
RNG = np.random.default_rng(20261129)


# ------------------------------------------------------------------ data
def fred_q(sid, how="mean"):
    d = pd.read_csv(RAW / f"{sid}.csv", parse_dates=["observation_date"]).set_index("observation_date")[sid]
    d = pd.to_numeric(d, errors="coerce")
    return d.resample("QS").mean() if how == "mean" else d.resample("QS").last()


def ons_m(fname):
    df = pd.read_csv(RAW / fname, header=None, names=["d", "v"], dtype=str)
    df = df[df.d.str.match(r"^\d{4} [A-Z]{3}$", na=False)]
    return pd.Series(df.v.astype(float).values, index=pd.to_datetime(df.d, format="%Y %b")).resample("QS").mean()


def boe_q(col):
    q = pd.read_excel(RAW / "boe_millennium.xlsx", sheet_name="Q1. Qrtly headline series", header=None).iloc[7:].copy()
    q[0] = q[0].ffill()
    q = q[pd.to_numeric(q[0], errors="coerce").notna()]
    idx = pd.PeriodIndex([f"{int(y)}{p}" for y, p in zip(q[0], q[1])], freq="Q").to_timestamp()
    return pd.Series(pd.to_numeric(q[col], errors="coerce").values, index=idx)


def splice(old, new):
    old = old.dropna(); new = new.dropna()
    common = old.index.intersection(new.index)[:4]
    k = (old[common] / new[common]).mean()
    return pd.concat([old, new[new.index > old.index.max()] * k])


def ann(s):
    return 400 * np.log(s).diff()


def oecd_manuf_uk():
    e = pd.read_csv(RAW / "oecd_hou_ear.csv", low_memory=False)
    e = e[(e.FREQ == "Q") & (e.ACTIVITY == "C") & (e.SECTOR == "S1") & (e.REF_AREA == "GBR") & (e.ADJUSTMENT == "Y")]
    s = e.set_index("TIME_PERIOD").OBS_VALUE
    s.index = pd.PeriodIndex(s.index.str.replace("-", ""), freq="Q").to_timestamp()
    return s.sort_index()


def build():
    us, uk = load("US"), load("UK")
    # --- US
    U = pd.DataFrame(index=us.index)
    U["u"] = us.u
    U["gap"] = us.u - fred_q("NROU").reindex(us.index)
    prices = {"CPI": fred_q("CPIAUCSL"), "PCE": fred_q("PCEPI"), "CPI ex shelter": fred_q("CUSR0000SA0L2")}
    wages = {"Comp/hour": fred_q("COMPNFB"), "ULC": fred_q("ULCNFB"), "AHE prod.": fred_q("AHETPI")}
    for k, v in prices.items(): U["p:" + k] = ann(v.reindex(us.index))
    for k, v in wages.items(): U["w:" + k] = ann(v.reindex(us.index))
    U["oil"] = ann(fred_q("WTISPLC").reindex(us.index))
    U["imp"] = ann(fred_q("A021RD3Q086SBEA").reindex(us.index))
    U["d_controls"] = ((U.index >= "1971-07-01") & (U.index <= "1974-01-01")).astype(float)
    U["d_decontrol"] = ((U.index >= "1974-04-01") & (U.index <= "1975-01-01")).astype(float)
    # --- UK
    K = pd.DataFrame(index=uk.index)
    K["u"] = uk.u
    trend = hpfilter(uk.u.dropna(), lamb=1600)[1]
    K["gap"] = uk.u - trend.reindex(uk.index)
    cpi = splice(boe_q(14).loc["1950":], ons_m("d7bt.csv"))
    rpix = splice(boe_q(16).loc["1950":], ons_m("ons_chmk.csv"))
    awe = splice(boe_q(18).loc["1950":], ons_m("kab9.csv"))
    K["p:CPI"] = ann(cpi.reindex(uk.index)); K["p:RPIX"] = ann(rpix.reindex(uk.index))
    K["p:Cons. deflator"] = ann(boe_q(17).reindex(uk.index))   # BoE household consumption deflator, to 2016
    K["w:AWE"] = ann(awe.reindex(uk.index)); K["w:Manuf. hourly"] = ann(oecd_manuf_uk().reindex(uk.index))
    usd_gbp = splice(boe_q(35).loc["1950":], fred_q("DEXUSUK")).reindex(uk.index)
    K["oil"] = ann((fred_q("WTISPLC").reindex(uk.index) / usd_gbp))
    K["imp"] = -ann(usd_gbp)                       # sterling depreciation, annualised %
    vat = {"1979-07-01": 7.0, "1991-04-01": 2.5, "2008-10-01": -2.5, "2010-01-01": 2.5, "2011-01-01": 2.5}
    K["vat"] = 0.0
    for d, v in vat.items(): K.loc[d, "vat"] = v
    pol = [("1966-07-01", "1969-10-01"), ("1972-10-01", "1974-04-01"), ("1975-07-01", "1979-01-01")]
    K["d_controls"] = 0.0; K["d_decontrol"] = 0.0
    for a, b in pol:
        K.loc[a:b, "d_controls"] = 1.0
        end = pd.Timestamp(b)
        K.loc[end + pd.DateOffset(months=3): end + pd.DateOffset(months=12), "d_decontrol"] = 1.0
    K["d_threshold"] = ((K.index >= "1973-10-01") & (K.index <= "1974-10-01")).astype(float)
    return {"US": U, "UK": K}


CONTROLS = {"US": ["oil", "imp", "d_controls", "d_decontrol"],
            "UK": ["oil", "imp", "vat", "d_controls", "d_decontrol", "d_threshold"]}
EXO_LAGGED = {"oil", "imp"}   # these enter with lags 0..L; dummies enter contemporaneously


# ------------------------------------------------------------------ ADL machinery (numpy)
def design(df, y, x, L, ctrl, slack="u"):
    cols = {"const": np.ones(len(df))}
    for k in range(1, L + 1):
        cols[f"y{k}"] = df[y].shift(k).values
    for k in range(0, L + 1):
        cols[f"x{k}"] = df[x].shift(k).values
    for k in range(1, L + 1):
        cols[f"s{k}"] = df[slack].shift(k).values
    for c in ctrl:
        if c in EXO_LAGGED:
            for k in range(0, L + 1):
                cols[f"{c}{k}"] = df[c].shift(k).values
        else:
            cols[c] = df[c].values
    X = pd.DataFrame(cols, index=df.index)
    d = pd.concat([df[y].rename("Y"), X], axis=1).dropna()
    return d.Y.values, d.drop(columns="Y"), d.index


def lr(beta, names, L):
    bx = sum(beta[names.index(f"x{k}")] for k in range(L + 1))
    by = sum(beta[names.index(f"y{k}")] for k in range(1, L + 1))
    return bx / (1 - by)


def fit_pair(df, wcol, pcol, L, ctrl):
    """Both ADL equations on a common sample. Returns (theta_w, theta_p, objects for the bootstrap)."""
    d = df.rename(columns={wcol: "W", pcol: "P"})
    yw, Xw, iw = design(d, "W", "P", L, ctrl)
    yp, Xp, ip = design(d, "P", "W", L, ctrl)
    common = iw.intersection(ip)
    mw = iw.isin(common); mp = ip.isin(common)
    yw, Xw = yw[mw], Xw.values[mw]; yp, Xp = yp[mp], Xp.values[mp]
    names_w = list(design(d, "W", "P", L, ctrl)[1].columns)
    bw = np.linalg.lstsq(Xw, yw, rcond=None)[0]; bp = np.linalg.lstsq(Xp, yp, rcond=None)[0]
    tw, tp = lr(bw, names_w, L), lr(bp, names_w, L)
    return tw, tp, dict(Xw=Xw, Xp=Xp, bw=bw, bp=bp, ew=yw - Xw @ bw, ep=yp - Xp @ bp, names=names_w, n=len(yw))


def wild_joint(obj, L, B=999):
    """Joint wild bootstrap with fixed regressors: the same Rademacher draw multiplies both equations'
    residuals at each date, so their cross-correlation and heteroskedasticity are kept."""
    out = np.empty((B, 2))
    for b in range(B):
        v = RNG.choice([-1.0, 1.0], size=obj["n"])
        yw = obj["Xw"] @ obj["bw"] + obj["ew"] * v
        yp = obj["Xp"] @ obj["bp"] + obj["ep"] * v
        bw = np.linalg.lstsq(obj["Xw"], yw, rcond=None)[0]; bp = np.linalg.lstsq(obj["Xp"], yp, rcond=None)[0]
        out[b] = lr(bw, obj["names"], L), lr(bp, obj["names"], L)
    return out


# ------------------------------------------------------------------ VAR bootstrap-after-bootstrap
def var_fit(Y, L):
    T, k = Y.shape
    X = np.column_stack([np.ones(T - L)] + [Y[L - j - 1:T - j - 1] for j in range(L)])
    B = np.linalg.lstsq(X, Y[L:], rcond=None)[0]
    E = Y[L:] - X @ B
    return B, E


def companion(B, k, L):
    A = B[1:].T  # k x kL
    C = np.zeros((k * L, k * L)); C[:k] = A
    if L > 1:
        C[k:, :-k] = np.eye(k * (L - 1))
    return C


def max_root(B, k, L):
    return float(np.max(np.abs(np.linalg.eigvals(companion(B, k, L)))))


def simulate(B, E, Y0, T, k, L):
    Y = np.zeros((T, k)); Y[:L] = Y0
    idx = RNG.integers(0, len(E), size=T)
    for t in range(L, T):
        x = np.concatenate([[1.0]] + [Y[t - j - 1] for j in range(L)])
        Y[t] = x @ B + E[idx[t]]
    return Y


def var_boot(df, wcol, pcol, L=4, B1=300, B2=1000):
    d = df[["u", wcol, pcol]].dropna()
    Y = d.values; T, k = Y.shape
    Bh, E = var_fit(Y, L)
    root_raw = max_root(Bh, k, L)
    # first stage: bias of the VAR coefficients
    acc = np.zeros_like(Bh)
    for _ in range(B1):
        Ys = simulate(Bh, E, Y[:L], T, k, L)
        acc += var_fit(Ys, L)[0]
    bias = acc / B1 - Bh
    Bc = Bh - bias
    if max_root(Bc, k, L) >= 1:          # shrink correction until stationary
        for delta in np.linspace(0.99, 0, 100):
            Bc = Bh - delta * bias
            if max_root(Bc, k, L) < 1:
                break
    root_bc = max_root(Bc, k, L)
    # second stage: gains on histories simulated from the bias-corrected VAR
    gains, roots, tws, tps = [], [], [], []
    cols = ["u", wcol, pcol]
    for _ in range(B2):
        Ys = simulate(Bc, E, Y[:L], T, k, L)
        sdf = pd.DataFrame(Ys, columns=cols)
        try:
            tw, tp, _ = fit_pair(sdf, wcol, pcol, L, [])
        except Exception:
            continue
        tws.append(tw); tps.append(tp); gains.append(tw * tp)
        roots.append(max_root(var_fit(Ys, L)[0], k, L))
    tw0, tp0, _ = fit_pair(df, wcol, pcol, L, [])
    g0 = tw0 * tp0
    g = np.array(gains); tws = np.array(tws); tps = np.array(tps)
    # pseudo-true gain of the bias-corrected DGP: estimate on one very long simulated history
    long = []
    for _ in range(5):
        Yl = simulate(Bc, E, Y[:L], 4000, k, L)
        if np.all(np.isfinite(Yl)) and np.abs(Yl).max() < 1e6:
            twl, tpl, _ = fit_pair(pd.DataFrame(Yl[200:], columns=cols), wcol, pcol, L, [])
            long.append(twl * tpl)
    g_star = float(np.median(long)) if long else np.nan
    dev = g - g_star if np.isfinite(g_star) else g - np.median(g)
    bias = float(np.median(dev))
    # basic (recentred) bootstrap interval around the bias-corrected estimate
    lo, hi = g0 - bias - np.percentile(dev - bias, 95), g0 - bias - np.percentile(dev - bias, 5)
    dist = g0 - bias - (dev - bias)
    return {"theta_w": tw0, "theta_p": tp0, "gain": g0,
            "gain_bias_corrected": g0 - bias, "small_sample_bias": bias, "pseudo_true_gain_of_dgp": g_star,
            "gain_ci90": [float(lo), float(hi)],
            "share_draws_gain_ge_1": float((dist >= 1).mean()),
            "theta_w_ci90": [float(np.percentile(tws, 5)), float(np.percentile(tws, 95))],
            "theta_p_ci90": [float(np.percentile(tps, 5)), float(np.percentile(tps, 95))],
            "var_max_root": root_raw, "var_max_root_bias_corrected": root_bc,
            "root_ci90": [float(np.percentile(roots, 5)), float(np.percentile(roots, 95))], "n": T}


# ------------------------------------------------------------------ revision 2: headline with valid inference
ERAS = {"US": [("1955-1982", "1955", "1982"), ("1983-2019", "1983", "2019"), ("1993-2019", "1993", "2019")],
        "UK": [("1955-1982", "1955", "1982"), ("1983-2019", "1983", "2019"), ("1983-1992", "1983", "1992"), ("1993-2019", "1993", "2019")]}
BASE = {"US": ("w:Comp/hour", "p:CPI"), "UK": ("w:AWE", "p:CPI")}


def headline(D):
    rows = []
    for c in ["US", "UK"]:
        for era, a, b in ERAS[c]:
            s = D[c].loc[a:b]
            w, p = BASE[c]
            r = var_boot(s, w, p)
            # joint wild bootstrap (fixed design) for comparison with the old delta method
            tw, tp, obj = fit_pair(s, w, p, 4, [])
            wb = wild_joint(obj, 4)
            gw = wb[:, 0] * wb[:, 1]
            rows.append({"country": c, "era": era, **{k: v for k, v in r.items()},
                         "wild_gain_ci90": [float(np.percentile(gw, 5)), float(np.percentile(gw, 95))],
                         "wild_share_ge_1": float((gw >= 1).mean())})
    return rows


# ------------------------------------------------------------------ revision 3 + 7: specification curve
def spec_curve(D, B=399):
    rows = []
    eras = {"US": [("1955-1982", "1955", "1982"), ("1983-2019", "1983", "2019")],
            "UK": [("1955-1982", "1955", "1982"), ("1983-2019", "1983", "2019")]}
    for c, df in D.items():
        wcols = [x for x in df if x.startswith("w:")]
        pcols = [x for x in df if x.startswith("p:")]
        for era, a, b in eras[c]:
            s = df.loc[a:b]
            for w in wcols:
                for p in pcols:
                    for L in [2, 4, 6]:
                        for ctrl_name, ctrl in [("none", []), ("oil, imports, policy dummies", CONTROLS[c])]:
                            try:
                                tw, tp, obj = fit_pair(s, w, p, L, ctrl)
                            except Exception:
                                continue
                            if obj["n"] < 40:
                                continue
                            wb = wild_joint(obj, L, B)
                            g = wb[:, 0] * wb[:, 1]
                            rows.append({"country": c, "era": era, "wage": w[2:], "price": p[2:], "lags": L, "controls": ctrl_name,
                                         "theta_w": tw, "theta_p": tp, "gain": tw * tp,
                                         "lo90": np.percentile(g, 5), "hi90": np.percentile(g, 95),
                                         "share_ge_1": (g >= 1).mean(), "n": obj["n"]})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ revision 7: state dependence
def state_dependence(D, B=999):
    """Loop gain in tight (unemployment gap < 0) vs slack quarters. Each pass-through coefficient is
    allowed to differ by state (x lags interacted with a tight-state dummy measured at t-1)."""
    rows = []
    for c, df in D.items():
        w, p = BASE[c]
        for era, a, b in [("1955-2019", "1955", "2019"), ("1983-2026", "1983", "2026"), ("1955-1982", "1955", "1982")]:
            s = df.loc[a:b].copy()
            s["tight"] = (s.gap.shift(1) < 0).astype(float)
            res = {}
            for state in [1.0, 0.0]:
                # estimate on the full era with interactions; recover state-specific long-run effects
                out = []
                for y, x in [(w, p), (p, w)]:
                    d = s.rename(columns={y: "Y", x: "X"})
                    cols = {"const": np.ones(len(d)), "tight": d.tight.values}
                    for k in range(1, 5):
                        cols[f"y{k}"] = d.Y.shift(k).values
                        cols[f"y{k}t"] = (d.Y.shift(k) * d.tight).values
                    for k in range(0, 5):
                        cols[f"x{k}"] = d.X.shift(k).values
                        cols[f"x{k}t"] = (d.X.shift(k) * d.tight).values
                    for k in range(1, 5): cols[f"s{k}"] = d.u.shift(k).values
                    for cc in CONTROLS[c]:
                        if cc in EXO_LAGGED:
                            for k in range(0, 5): cols[f"{cc}{k}"] = d[cc].shift(k).values
                        else:
                            cols[cc] = d[cc].values
                    X = pd.DataFrame(cols, index=d.index)
                    dd = pd.concat([d.Y.rename("YY"), X], axis=1).dropna()
                    out.append((dd.YY.values, dd.drop(columns="YY"), dd.index))
                (yw, Xw, iw), (yp, Xp, ip) = out
                common = iw.intersection(ip)
                yw, Xw = yw[iw.isin(common)], Xw[iw.isin(common)]; yp, Xp = yp[ip.isin(common)], Xp[ip.isin(common)]
                names = list(Xw.columns); Xw = Xw.values; Xp = Xp.values
                bw = np.linalg.lstsq(Xw, yw, rcond=None)[0]; bp = np.linalg.lstsq(Xp, yp, rcond=None)[0]

                def lr_state(beta, st):
                    bx = sum(beta[names.index(f"x{k}")] + st * beta[names.index(f"x{k}t")] for k in range(5))
                    by = sum(beta[names.index(f"y{k}")] + st * beta[names.index(f"y{k}t")] for k in range(1, 5))
                    return bx / (1 - by)
                ew, ep = yw - Xw @ bw, yp - Xp @ bp
                draws = []
                for _ in range(B):
                    v = RNG.choice([-1.0, 1.0], size=len(yw))
                    b1 = np.linalg.lstsq(Xw, Xw @ bw + ew * v, rcond=None)[0]
                    b2 = np.linalg.lstsq(Xp, Xp @ bp + ep * v, rcond=None)[0]
                    draws.append((lr_state(b1, 1) * lr_state(b2, 1), lr_state(b1, 0) * lr_state(b2, 0)))
                draws = np.array(draws)
                res = {"gain_tight": lr_state(bw, 1) * lr_state(bp, 1), "gain_slack": lr_state(bw, 0) * lr_state(bp, 0),
                       "wfp_tight": lr_state(bw, 1), "wfp_slack": lr_state(bw, 0),
                       "pfw_tight": lr_state(bp, 1), "pfw_slack": lr_state(bp, 0),
                       "tight_ci90": list(np.percentile(draws[:, 0], [5, 95])), "slack_ci90": list(np.percentile(draws[:, 1], [5, 95])),
                       "diff_ci90": list(np.percentile(draws[:, 0] - draws[:, 1], [5, 95])),
                       "share_tight_quarters": float(s.tight.mean()), "n": len(yw)}
                break
            rows.append({"country": c, "era": era, **res})
    return rows


# ------------------------------------------------------------------ revision 3: economy-wide panel (annual)
def panel_annual(B=999):
    eo = pd.read_csv(RAW / "oecd_eo_annual.csv")
    piv = eo.pivot_table(index=["REF_AREA", "TIME_PERIOD"], columns="MEASURE", values="OBS_VALUE")
    cpi = pd.read_csv(RAW / "oecd_cpi.csv")
    cpi["year"] = cpi.TIME_PERIOD.str[:4].astype(int)
    cpia = cpi.groupby(["REF_AREA", "year"]).OBS_VALUE.mean()
    rows = []
    for c in piv.index.get_level_values(0).unique():
        d = piv.loc[c].copy()
        d.index = d.index.astype(int)
        d["cpi"] = cpia.loc[c] if c in cpia.index.get_level_values(0) else np.nan
        d["dw"] = 100 * np.log(d.WAGE / d.EE).diff()
        d["dp"] = 100 * np.log(d.cpi).diff()
        d["dm"] = 100 * np.log(d.PMGS).diff()
        d["u"] = d.UNR
        for era, a, b in [("1961-1982", 1961, 1982), ("1983-2019", 1983, 2019)]:
            s = d.loc[a - 3:b]
            s = s.loc[s.index >= a - 3]
            for ctrl_name, ctrl in [("none", []), ("import prices", ["dm"])]:
                sd = s.rename(columns={"dm": "imp"})
                cc = ["imp"] if ctrl else []
                try:
                    tw, tp, obj = fit_pair(sd.loc[a - 2:b], "dw", "dp", 1, cc)
                except Exception:
                    continue
                if obj["n"] < 15:
                    continue
                rows.append({"country": c, "era": era, "controls": ctrl_name, "theta_w": tw, "theta_p": tp, "gain": tw * tp, "n": obj["n"]})
    t = pd.DataFrame(rows)
    # mean-group gain with a bootstrap over countries
    mg = []
    for (era, ctrl), g in t.groupby(["era", "controls"]):
        vals = g.gain.clip(-3, 3).values
        bs = [np.median(RNG.choice(vals, size=len(vals))) for _ in range(B)]
        mg.append({"era": era, "controls": ctrl, "countries": len(vals), "median_gain": float(np.median(vals)),
                   "median_ci90": list(np.percentile(bs, [5, 95])), "share_countries_gain_ge_1": float((vals >= 1).mean())})
    return t, pd.DataFrame(mg)


def main():
    D = build()
    summary = {}
    H = headline(D)
    summary["headline"] = H
    pd.DataFrame(H).to_csv(RES / "rev_headline.csv", index=False)
    for r in H:
        print(r["country"], r["era"], "gain", round(r["gain"], 2), "bc", round(r["gain_bias_corrected"], 2),
              "CI", np.round(r["gain_ci90"], 2), "P(>=1)", round(r["share_draws_gain_ge_1"], 3),
              "root", round(r["var_max_root"], 3), "->bc", round(r["var_max_root_bias_corrected"], 3), np.round(r["root_ci90"], 3),
              "| wild CI", np.round(r["wild_gain_ci90"], 2), "| bias", round(r["small_sample_bias"], 2), "g*", round(r["pseudo_true_gain_of_dgp"], 2))
    SC = spec_curve(D)
    SC.round(4).to_csv(RES / "rev_spec_curve.csv", index=False)
    pd.set_option("display.width", 250)
    agg = SC.groupby(["country", "era"]).agg(specs=("gain", "size"), median=("gain", "median"), p10=("gain", lambda x: x.quantile(.1)),
                                             p90=("gain", lambda x: x.quantile(.9)), share_ci_includes_1=("hi90", lambda x: float((x >= 1).mean())))
    print(agg.round(2).to_string())
    summary["spec_curve_summary"] = agg.round(3).reset_index().to_dict(orient="records")
    for keys, g in SC.groupby(["country", "era", "controls"]):
        print(keys, "median gain", round(g.gain.median(), 2))
    for keys, g in SC.groupby(["country", "era", "price"]):
        print(keys, "median gain", round(g.gain.median(), 2))
    for keys, g in SC.groupby(["country", "era", "wage"]):
        print(keys, "median gain", round(g.gain.median(), 2))
    SD = state_dependence(D)
    pd.DataFrame(SD).to_csv(RES / "rev_state_dependence.csv", index=False)
    summary["state_dependence"] = SD
    for r in SD:
        print("state", r["country"], r["era"], "tight", round(r["gain_tight"], 2), np.round(r["tight_ci90"], 2), "slack", round(r["gain_slack"], 2),
              np.round(r["slack_ci90"], 2), "diff CI", np.round(r["diff_ci90"], 2), "tight share", round(r["share_tight_quarters"], 2))
    PT, MG = panel_annual()
    PT.round(3).to_csv(RES / "rev_panel_annual.csv", index=False)
    MG.to_csv(RES / "rev_panel_annual_mg.csv", index=False)
    summary["panel_annual"] = MG.to_dict(orient="records")
    print(PT.round(2).to_string(index=False))
    print(MG.round(2).to_string(index=False))
    json.dump(summary, open(RES / "rev_summary.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
