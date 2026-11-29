"""Build quarterly US and UK wage/price/slack panels from raw downloads.

Raw files (in data/raw):
  FRED:  CPIAUCSL, COMPNFB, ULCNFB, OPHNFB, IPDNBS, UNRATE  (US)
  BoE "A millennium of macroeconomic data" v3.1 (UK, to 2016)
  ONS:   D7BT (CPI index), KAB9 (AWE total pay, GB, SA), MGSX (unemp. rate)

Output: data/us_q.csv, data/uk_q.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw"
OUT = HERE / "data"


def fred(sid):
    df = pd.read_csv(RAW / f"{sid}.csv", parse_dates=["observation_date"])
    s = df.set_index("observation_date")[sid].astype(float)
    return s.resample("QS").mean()


def ons(fname, freq):
    """ONS generator CSV -> series at monthly ('M') or quarterly ('Q') frequency."""
    df = pd.read_csv(RAW / fname, header=None, names=["d", "v"], dtype=str)
    if freq == "M":
        df = df[df.d.str.match(r"^\d{4} [A-Z]{3}$", na=False)]
        idx = pd.to_datetime(df.d, format="%Y %b")
    else:
        df = df[df.d.str.match(r"^\d{4} Q\d$", na=False)]
        idx = pd.PeriodIndex(df.d.str.replace(" ", ""), freq="Q").to_timestamp()
    s = pd.Series(df.v.astype(float).values, index=idx)
    return s.resample("QS").mean() if freq == "M" else s


def splice(old, new):
    """Ratio-splice `new` onto `old` using the average overlap of the first 4 common quarters."""
    common = old.dropna().index.intersection(new.dropna().index)[:4]
    k = (old[common] / new[common]).mean()
    out = old.copy()
    later = new.index[new.index > old.dropna().index.max()]
    out = pd.concat([out.dropna(), new[later] * k])
    return out


def build_us():
    df = pd.DataFrame({
        "cpi": fred("CPIAUCSL"),
        "wage": fred("COMPNFB"),     # compensation per hour, nonfarm business
        "ulc": fred("ULCNFB"),
        "prod": fred("OPHNFB"),
        "defl": fred("IPDNBS"),      # nonfarm business implicit price deflator
        "unemp": fred("UNRATE"),
    })
    return df.loc["1948":].dropna(subset=["cpi", "wage"])


def build_uk():
    q = pd.read_excel(RAW / "boe_millennium.xlsx", sheet_name="Q1. Qrtly headline series", header=None)
    q = q.iloc[7:].copy()
    q[0] = q[0].ffill()
    q = q[pd.to_numeric(q[0], errors="coerce").notna()]
    idx = pd.PeriodIndex([f"{int(y)}{p}" for y, p in zip(q[0], q[1])], freq="Q").to_timestamp()
    boe = pd.DataFrame({
        "cpi": pd.to_numeric(q[14], errors="coerce").values,
        "wage": pd.to_numeric(q[18], errors="coerce").values,
        "defl": pd.to_numeric(q[19], errors="coerce").values,
    }, index=idx)

    # Annual unemployment (BoE A1) interpolated to quarters for the pre-1971 period
    a = pd.read_excel(RAW / "boe_millennium.xlsx", sheet_name="A1. Headline series", header=None)
    a = a[pd.to_numeric(a[0], errors="coerce").notna()]
    ua = pd.Series(pd.to_numeric(a[27], errors="coerce").values,
                   index=pd.to_datetime(a[0].astype(int).astype(str) + "-07-01"))
    ua = ua.loc["1945":"1972"].resample("QS").interpolate()

    cpi = splice(boe["cpi"].loc["1950":], ons("d7bt.csv", "M"))
    wage = splice(boe["wage"].loc["1950":], ons("kab9.csv", "M"))
    u = ons("mgsx.csv", "Q")
    unemp = pd.concat([ua.loc[: u.index.min() - pd.Timedelta(days=1)], u])

    df = pd.DataFrame({"cpi": cpi, "wage": wage, "unemp": unemp})
    return df.loc["1950":"2026-07-01"].dropna(subset=["cpi", "wage"])


def main():
    us, uk = build_us(), build_uk()
    us.to_csv(OUT / "us_q.csv", index_label="date")
    uk.to_csv(OUT / "uk_q.csv", index_label="date")
    for n, d in [("US", us), ("UK", uk)]:
        print(n, d.index.min().date(), d.index.max().date(), len(d), "quarters")
        print(d.notna().sum().to_dict())


if __name__ == "__main__":
    sys.exit(main())
