# Do wage-price spirals exist? Evidence from the US and UK, 1950s–2026

**Short answer (revised after a simulated referee review, see `referee_report.md` and section 10 below):**

- **1965–1981.** Wages and prices fed each other most strongly then. But how strong the loop was is not pinned down: once uncertainty is measured jointly, the US 1955–82 loop gain has a 90% interval of 0.09–3.15. Controlling for oil prices, import prices and policy episodes removes about 40% (US) and two-thirds (UK) of the 1970s loop.
- **US since 1983.** Firmly no spiral: the gain is 0.12 (−0.07 to 0.30), and all 54 specifications reject a gain of 1.
- **UK since 1983.**
  - The loop persisted until the early 1990s (1983–92: bias-corrected gain 0.86, interval 0.47–1.39).
  - After 1993 it can't be measured precisely because inflation barely moved (McLeay–Tenreyro).
  - The UK loop is mainly a tight-labour-market phenomenon: 0.90 when unemployment is below trend, 0.04 when above.
- **2021–23.** The loop stayed weak.
- **Today.** UK services can't be ruled out (gain 0.69), but that test has low power. Firm surveys are monitoring evidence, not tests.
- **Explanation.** Formal inflation targets made no robust difference: the loop had mostly faded before adoption (section 11). Earlier credibility events explain the loop's end clearly in the US and Japan. In much of Europe and in the UK the loop weakened in 1974–78, before their policy turns (section 12). Credibility is part of the story, not all of it.

## Data

Quarterly data. Growth rates are annualised log changes for the regressions and year-on-year changes for the episode analysis.

| | US (1948Q1–2026Q3) | UK (1950Q1–2026Q3) |
|---|---|---|
| Prices | CPI-U (FRED `CPIAUCSL`) | BoE *Millennium* spliced CPI to 2016, extended with ONS CPI `D7BT` |
| Wages | Compensation per hour, nonfarm business (`COMPNFB`); unit labour cost (`ULCNFB`) as a robustness check | BoE spliced Average Weekly Earnings to 2016, extended with ONS AWE `KAB9` |
| Slack | Unemployment rate (`UNRATE`) | BoE annual unemployment, interpolated, to 1970; ONS LFS rate `MGSX` from 1971 |

The main samples start in 1955. There are three sample windows: the full sample, a **high-inflation era (1955–1982)** and an **anchored era (1983–2019)**. The anchored era starts after the Volcker and early-Thatcher disinflations and ends before the pandemic.

## Tests

1. **Granger causality.** Do lags of price inflation help predict wage growth, and the other way round? Each test controls for own lags and unemployment, uses 4 lags and HAC standard errors.
2. **Loop gain.** This is the core test of the spiral mechanism.
   - θ<sub>w</sub> is the long-run pass-through from inflation into wage growth. θ<sub>p</sub> is the pass-through from wage growth into inflation. Both come from ADL(4) models with unemployment as a control.
   - A shock only keeps amplifying through the loop if **θ<sub>w</sub>·θ<sub>p</sub> ≥ 1**. Below 1, each round of catch-up is smaller than the last and the process dies out.
   - The table reports a delta-method 90% confidence interval and the one-sided p-value for H₀: gain ≥ 1.
3. **VAR(4) impulse responses**, with variables ordered unemployment, wages, prices. If a 1pp price shock raises wages, does that feed back into prices?
4. **Spiral-episode event study**, using the definition from Alvarez et al. (IMF WP/22/221).
   - An episode starts when, in at least 3 of 4 quarters, inflation and wage growth both accelerate, real wage growth is flat or falling, and unemployment is flat or falling.
   - The test then checks what happens over the next 8 quarters.
5. **Sustained acceleration spells.** These are windows where inflation and wage growth both rise in at least 5 of 8 consecutive quarters.

Reproduce: `./download_data.sh && python build_data.py && python analysis.py && python union_test.py && python policy_test.py && python panel_test.py && python tvp_sector_test.py && python firm_expectations.py && python revisions.py && python it_test.py && python credibility_test.py` (needs pandas, statsmodels, matplotlib, openpyxl).

## Results

![History](figures/1_history.png)

### 1. Loop gain: a spiral was possible only in the high-inflation era

| | θ<sub>w</sub> (wages ← prices) | θ<sub>p</sub> (prices ← wages) | Loop gain | 90% CI | p (H₀: gain ≥ 1) |
|---|---|---|---|---|---|
| **US** 1955–2026 | 0.61 | 0.91 | 0.56 | 0.32 – 0.79 | 0.001 |
| **US** 1955–1982 | 0.62 | 1.80 | **1.12** | 0.47 – 1.77 | 0.62 |
| **US** 1983–2019 | 0.40 | 0.30 | **0.12** | −0.01 – 0.25 | <0.001 |
| **UK** 1955–2026 | 0.96 | 0.86 | 0.83 | 0.50 – 1.15 | 0.19 |
| **UK** 1955–1982 | 0.84 | 0.95 | **0.80** | 0.46 – 1.13 | 0.16 |
| **UK** 1983–2019 | 0.48 | 0.71 | **0.34** | −0.22 – 0.91 | 0.03 |

- **1955–82:** the spiral hypothesis cannot be rejected in either country. The point estimates are close to 1, so wage and price increases were passed through almost one-for-one.
- **1983–2019:** a self-sustaining spiral is rejected in both countries.
- **Robustness checks give the same picture:**
  - Using US unit labour costs instead of hourly compensation gives 1.26 (1955–82) and 0.20 (1983–2019).
  - Starting the UK sample in 1963, when monthly earnings data begin, gives 0.80.

Rolling 20-year windows show when the loop was strong. The rolling windows use a simpler one-year-ahead indexation regression, because ADL long-run multipliers blow up when inflation is close to a unit root.

- The gain only reaches the threshold of 1 in windows ending in the mid-1970s (US peak 1.04, UK peak 1.18) and around 1980 in the US.
- It collapses in the 2000s.
- In the latest window it is 0.06 in the US and 0.16 in the UK.

![Rolling pass-through](figures/2_rolling_passthrough.png)

### 2. Granger causality: the direction differed between the two countries

| p-values | US prices→wages | US wages→prices | UK prices→wages | UK wages→prices |
|---|---|---|---|---|
| 1955–2026 | 0.002 | <0.001 | 0.18 | <0.001 |
| 1955–1982 | **0.001** | 0.24 | 0.13 | **<0.001** |
| 1983–2019 | 0.22 | 0.11 | 0.83 | 0.08 |

- **US, before 1983:** wages *followed* prices. This is consistent with cost-of-living (COLA) clauses in union contracts.
- **UK, before 1983:** wage growth *led* inflation, the "wage-push" pattern of the 1970s. Cross-correlations agree: UK wage growth peaks 1–2 quarters ahead of inflation in 1965–82.
- **Anchored era:** neither direction is significant at 5% in either country.

### 3. VAR impulse responses: the feedback has largely vanished

![VAR IRFs](figures/3_var_irfs.png)

- **Before 1983:** a 1pp inflation shock raised wage growth for 3–4 years, and a wage shock raised inflation for just as long.
- **After 1983:** both responses are small and short-lived. In the US the wage response turns slightly negative after a year, and the price response to wages is close to zero after 6 quarters.
- **System persistence:** the largest VAR root falls from 1.03 to 0.97 in the UK and from 0.93 to 0.91 in the US. The UK pre-1983 system is explosive, which is the formal signature of a spiral.

### 4. Spiral-type episodes rarely led to sustained acceleration

![Episode paths](figures/4_episode_paths.png)

The IMF definition flags 4 episodes in each country:

| Country | Episodes |
|---|---|
| US | 1951Q2, 1968Q2, 1973Q3, 1979Q3 |
| UK | 1979Q3, 1989Q2, 2016Q4, 2022Q4 |

- Inflation was higher 8 quarters later in only 2 of the 4 episodes in each country.
- Median change in inflation 8 quarters later: +0.5pp in the US and −0.5pp in the UK. This matches the IMF's cross-country finding that such episodes usually fizzle out.

Strict "both accelerating" spells:

| Country | Spells |
|---|---|
| US | 1967–70, 1972–75, 1978–81, plus Korea in 1949–51 and a mild one in 1998–2000 |
| UK | 1969–71, 1973–75, 1978–80, 1988–90, 2015–17 |

### 5. 2021–2026: prices led and wages caught up, but there was no spiral

![Recent](figures/5_recent.png)

- **Prices moved first.** Inflation peaked at 8.6% (US, 2022Q2) and 10.8% (UK, 2022Q4), well ahead of wage growth, and real wages fell by up to 5.3% (US) and 4.6% (UK).
- **Then wages caught up.** UK wage growth peaked at 8.3% in 2023Q2, after inflation had already started falling.
- **The 2022Q4 UK episode is the clearest counter-example** to the spiral story. Inflation fell from 10.8% to 2.5% within 8 quarters even as real wages recovered by 3.6pp.
- **One thing to watch:** the UK's rolling price-from-wages coefficient has risen back to about 0.55. Wage costs are feeding into prices, especially services, more than in the 2010s. Wages are not responding strongly to past inflation (0.29), though, so the loop gain stays low at 0.16.

### 6. Union density: an amplifier, not the switch

`union_test.py` adds OECD/AIAS ICTWSS union density (% of employees, annual from 1960). It lets the indexation coefficients vary with density *and* with the inflation regime, so density isn't credited with what the regime did.

| Effect of +10pp density (p-value) | Wages ← prices | Prices ← wages |
|---|---|---|
| US, no regime control | +0.46 (<0.001) | +0.57 (0.001) |
| UK, no regime control | −0.01 (0.95) | +0.12 (0.15) |
| Pooled, no regime control | +0.11 (0.18) | +0.17 (0.04) |
| US, pre-1983 dummy | +0.56 (0.009) | −0.67 (0.09) |
| UK, pre-1983 dummy | −0.35 (0.09) | −0.03 (0.83) |
| Pooled, pre-1983 dummy | −0.28 (0.11) | −0.09 (0.45) |
| US, trend inflation | +0.47 (<0.001) | +0.42 (0.03) |
| UK, trend inflation | +0.53 (0.06) | +0.27 (0.05) |
| Pooled, trend inflation | +0.45 (0.003) | +0.24 (0.03) |

- **US:** density matters in every specification. But US density has fallen almost linearly since 1960, so it is close to a time trend.
- **UK and pooled:** with a pre-1983 regime dummy, density adds nothing and the regime carries the effect (pooled: +0.94 on wage pass-through, p = 0.004). With trend inflation as the regime measure, density comes back.
- **Timing cuts both ways:**
  - The US spiral of 1966–82 ran while density was falling toward 23%.
  - In the UK, the loop stayed fairly strong in 1983–97 (ADL gain 0.80, standard error 0.24), when density was still around 40%. It collapsed in 1998–2019, as density fell to 27% and the Bank of England became independent.

**Reading:** strong unions tighten the loop but are neither necessary nor sufficient. A spiral also needs inflation expectations to come loose and a central bank that accommodates.

![Union density](figures/6_union_density.png)

### 7. Interest rates, controls and expectations

`policy_test.py`. Data:
- **Policy rates:** FRED `FEDFUNDS`; Bank of England Bank Rate (`BOERUKM` to 1974, IADB `IUMABEDR` after).
- **Expectations:** Michigan 1-year (`MICH`), Cleveland Fed 10-year (`EXPINF10YR`), and the BoE Millennium dataset sheet Q7 (UK, 1965–2016).

**Real policy rates.** In 2021–23 real rates were as negative as in the 1970s, but no spiral followed.

| Average real policy rate | US | UK |
|---|---|---|
| 1973–79 | −0.4 (lowest −4.8) | −3.1 (lowest −14.3) |
| 1980–85 | +4.7 | +4.0 |
| 2021–23 | −3.3 (lowest −7.9) | −4.2 (lowest −8.4) |

**Fed policy rule.** This is the long-run response of the funds rate to 1pp of inflation.

| Period | Response |
|---|---|
| Before Volcker | 0.81 (SE 0.13), which breaks the Taylor principle |
| 1979Q3–2007 | 1.43 (SE 0.33) |
| 2008–26 | 0.84 (SE 0.58) |

The same regression is unstable for the UK, because Bank Rate targeted money growth, sterling or the ERM parity before 1992.

**Horse race.** I added the lagged real rate and union density to the pooled pass-through regressions. Neither factor clearly wins. Wage pass-through is slightly *higher* after high real rates (+0.15 per standard deviation, p = 0.07): rates respond to a loop that is already running, so the level of rates is a poor measure of credibility.

**Wage-price controls.** Wage growth was higher in the year after than during in 5 of 6 policies. The exception is Carter's voluntary guidelines.

| Policy | Wage growth during → year after |
|---|---|
| Nixon controls 1971–74 | 6.9% → 10.5% |
| Heath Stages I–III 1972–74 (threshold indexation) | 14.4% → 28.2% |
| Social Contract 1975–79 | Cut wage growth from 28% to under 9%, then rebounded above 20% after the Winter of Discontent |

**Expectations.**
- **US anchoring.** The sensitivity of US 10-year expectations to actual inflation was 0.43 in 1982–99, 0.17 in 2000–19 and 0.05 in 2020–26. In 2021–23, 10-year expectations peaked at 2.5%.
- **Pay follows expectations.** UK wage growth tracks forecasters' 1-year expectations in both eras (0.77 before 1983, 0.98 after). US wage growth tracked them to 1990 (0.62), but not significantly after.
- **Reading:** what changed is that expectations stopped following actual inflation.

**Conclusion.**
- Controls postpone the loop rather than break it.
- The level of interest rates is not a sufficient guide.
- Credibility and anchored long-term expectations are what cut the loop after 1980, and what held in 2021–23.

### What would bring it back

A spiral needs both pass-through rates near 1 at once. Wages currently respond only weakly to past inflation, so that is the half to watch. The risks are:

1. Inflation expectations coming unanchored, through political pressure on the central bank or deficits it is expected to finance.
2. Indexation through other channels:
   - UK: the National Living Wage is set relative to median earnings, benefits rise with CPI, and pensions rise under the triple lock.
   - US: Social Security cost-of-living adjustments.
   - Both: informal cost-of-living pay rises.
3. Tight labour markets, where workers gain bargaining power by switching jobs (as in the US in 2021–22).
4. A central bank that accommodates a supply shock.
5. Firms with pricing power. The UK price-from-wages coefficient is already back to about 0.55.

**Indicators to watch:**
- The rolling wages-from-prices coefficient climbing toward 1.
- Medium-term inflation expectations: 5-year, 5-year-forward breakevens and firm surveys.
- Pay settlements that cite past inflation.

### 8. Strengthening the evidence

**13-country panel** (`panel_test.py`). The panel uses OECD manufacturing hourly earnings, CPI and Economic Outlook unemployment, plus ICTWSS union density and bargaining coverage. Each country gets the same ADL loop-gain test as the main analysis.

| Loop gain | 1960–1982 | 1983–2019 |
|---|---|---|
| United States | 1.26 (p≥1 0.66) | 0.24 |
| Canada | 1.14 (0.62) | 0.25 |
| Belgium | 0.79 (0.12) | 0.26 |
| France | 0.66 (0.01) | 0.31 |
| Germany | 0.60 (0.10) | 0.09 |
| United Kingdom | 0.60 (0.01) | 0.20 |
| Finland | 0.54 | 0.16 |
| Japan | 0.46 | 0.05 |
| Italy | 0.40 | 0.42 |
| Denmark* | 0.26 | 0.57 |
| Norway* | 0.12 | 0.36 |
| Netherlands* | 0.06 | 0.31 |
| Sweden* | −0.34 | 0.39 |

\* Pre-1983 sample starts in 1970–72.

- **Spiral-strength loops were rare even before 1983:** the threshold can't be rejected only in the US and Canada, and marginally in Belgium and Germany.
- **After 1983 the spiral is rejected everywhere** (p ≤ 0.013).
- **The UK verdict depends on the wage measure:** 0.60 with manufacturing earnings, 0.80 with whole-economy AWE.
- **Rolling 15-year median gain across the panel:** 0.65 in windows ending 1975, about 0 from 2005 to 2020, and 0.16 in the latest window.
- **Institutions across countries after 1983:** the gain is higher where bargaining coverage is broader (+0.024 per 10pp, p = 0.013). Density is not significant (p = 0.14), and changes in density don't predict changes in the gain (p = 0.40).
- **Institutions within countries** (pooled, country-specific slopes, clustered SEs): density *lowers* wage indexation (−0.15 per 10pp, p = 0.015) but *raises* price pass-through (+0.15, p = 0.015). Coverage raises price pass-through (+0.13, p = 0.03). This is consistent with Calmfors–Driffill: encompassing unions restrain catch-up, and broad bargaining spreads wage costs into prices.

**Time-varying coefficients** (`tvp_sector_test.py`). These are Kalman-smoothed random-walk coefficients with a calibrated drift; MLE piles up at zero drift.

| | US | UK |
|---|---|---|
| Peak | 1974–80 (≈0.47) | 1974 (0.62) |
| Decline | Near zero by 1995 | Stays ≈0.3 to 1990, near zero by 2000 |
| Since 2021 | No rise | Back to about 0.15–0.17, driven by prices ← wages (about 0.5–0.6) |

Halving or doubling the drift leaves the peak in 1974–75 and doesn't change the timing.

**Services vs goods.** The loop is now concentrated in services.

| Loop gain | Services | Goods |
|---|---|---|
| US 1957–82 | 0.91 | 0.89 |
| US 1983–2019 | 0.34 | 0.04 |
| UK 1989–2026 | 0.69 (p≥1 = 0.12, not rejected) | 0.19 |

UK services: prices ← wages 0.96, wages ← prices 0.72.

### 9. Firm-survey expectations

`firm_expectations.py` uses three surveys:
- **Bank of England Decision Maker Panel** (UK, monthly 2017–2026; CPI expectations from May 2022).
- **Atlanta Fed Business Inflation Expectations** (US, monthly 2011–2026).
- **Cleveland Fed Survey of Firms' Inflation Expectations** (US, quarterly 2018–2026).

Regressions use monthly data with HAC(12) standard errors.

**The loop inside UK firms' plans (2022–26).**

| Test | Estimate |
|---|---|
| Expected pay growth ← CPI | 0.26 (SE 0.03) |
| Expected price growth ← expected pay growth | 0.92 (SE 0.14); 0.41 holding CPI fixed |
| Loop gain | 0.24 (SE 0.05) |

The asymmetry matches the macro estimates: pass-through into prices is full, and pay catch-up is weak.

**Plans predict outcomes.** These are regressions of realised growth 12 months later on today's expectation.

| Outcome | Coefficient | R² |
|---|---|---|
| UK own prices | 1.00 | 0.47 |
| UK pay | 1.20 | 0.82 |
| US unit costs | 1.07 | 0.47 |

**Anchoring.** Each figure is the rise in firms' expectations per 1pp of actual CPI inflation.

| Expectation | Sensitivity |
|---|---|
| UK CPI 1 year ahead | 0.55 |
| UK CPI 3 years ahead | 0.16 (peak 4.4% in 2022, now 2.7%) |
| US CPI 1 year ahead (SoFIE) | 0.63 |
| US unit costs 1 year ahead (BIE) | 0.24 |
| US unit costs 5–10 years ahead (BIE) | 0.08 |

US firms' 5-year CPI expectations peaked at 5.4% (Oct 2022) and are 3.3% now, well above market measures.

**2026 energy shock.** UK firms' expected price growth rose from 3.5% to 4.1% in 2026Q2 and is 4.0% now. Expected pay growth fell to 3.3%, and 3-year CPI expectations stayed at 2.7–2.9%. So far this is a price shock without a pay response.

### 10. Referee revisions 2, 3, 7 and 8 (`revisions.py`)

- **Joint inference.** A bias-corrected VAR bootstrap-after-bootstrap (Kilian 1998) gives 90% intervals for the gain:

  | Sample | Gain | Bias-corrected | 90% interval | Share of draws ≥ 1 |
  |---|---|---|---|---|
  | US 1955–82 | 1.12 | 1.77 | 0.09–3.15 | 0.88 |
  | US 1983–2019 | 0.12 | 0.17 | −0.07–0.30 | 0 |
  | US 1993–2019 | 0.01 | — | −0.13–0.09 | — |
  | UK 1955–82 | 0.80 | — | 0.55–1.26 | — |
  | UK 1983–92 | 0.54 | 0.86 | 0.47–1.39 | — |
  | UK 1993–2019 | −0.31 | — | −1.11–1.51 | — |
  | UK 1983–2019 | 0.34 | 0.77 | −0.26–2.28 | — |

  The UK 1955–82 VAR is explosive, so no bias correction is applied there. The earlier UK post-1983 "rejected" verdict doesn't survive.
- **Specification curve** (168 estimates: wage measure × price measure × lags 2/4/6 × controls).
  - The price measure barely matters (US CPI, PCE and CPI ex shelter give similar results).
  - The wage measure does (US 1970s median 0.36–0.91).
  - Controls cut the 1970s medians from 0.97 to 0.59 (US) and from 0.69 to 0.23 (UK).
  - In US 1983–2019, 0% of specification intervals include 1.
- **State dependence.**
  - UK: 0.90 in tight markets vs 0.04 in slack (difference interval 0.44–1.97).
  - US: no such pattern.
- **Economy-wide annual panel.** No country reaches 1 in either era, and the median falls only from 0.54 to 0.42. The steep fall in the manufacturing panel partly reflects manufacturing.
- **Softened claims.**
  - Credibility is described as "fits best, untested".
  - UK services is a failure to reject, with power ≈ 1/3.
  - The firm-survey results are descriptive.
  - The union results are reconciled, with the price-side finding the most consistent.

### 11. Did inflation targeting break the loop? (`it_test.py`)

**Design.** A stacked difference-in-differences over 13 OECD economies.
- **Adopters:** Canada 1991, UK 1992, Sweden/Finland 1993, Norway 2001, and Belgium/Germany/France/Italy/Netherlands at the ECB start (1999).
- **Clean controls:** US (target from 2012), Japan (2013) and Denmark (peg).
- **Outcome:** the loop gain over the 10 years before adoption vs the 10 years after.

**Results.**

| Test | Effect on loop gain |
|---|---|
| Main | −0.10 (90% CI −0.18 to −0.03); 8/10 negative; randomisation p = 0.14 |
| ADL measure | +0.03 (no effect) |
| Japan dropped from controls | +0.04 (no effect) |
| National targeters only | −0.06 (not significant) |
| Placebo (dates 10 years earlier) | +0.18 |

- **Components** (Japan dropped from controls): prices ← wages fell by 0.21 (CI −0.43 to −0.00); wages ← prices rose by 0.50.
- **Event study:** flat around adoption; slightly negative only 8–10 years later.

**Reading.** The loop had largely faded before formal targets in most countries, so adoption made no robust difference to the loop gain. The credibility that mattered was earned earlier (early-1980s disinflations, Bundesbank, ERM), and targets locked it in. The consistent change after adoption is lower pass-through of wage costs into prices (cf. Taylor 2000).

### 12. Did earlier credibility gains break the loop? (`credibility_test.py`)

**Design.** For each of 13 countries, a sup-F search over 1962–2007 dates the quarter when the loop weakened most sharply: both pass-through coefficients change, restricted to falls in the loop gain. Each break is compared with that country's narrative credibility event, which was dated before the breaks were estimated (Volcker 1979, MTFS 1980, Bundesbank targeting 1975, franc fort 1983, Bank of Italy divorce 1981, guilder–D-mark 1983, Crow 1988, and so on).

**Results.**

| Gap between break and… | Mean (years) | Random-shuffle p |
|---|---|---|
| Own credibility event | 6.3 | 0.04 |
| Data-dated disinflation start | 6.7 | 0.14 |
| Best common date (1978) | 7.3 | – |
| Inflation-target date | 18.8 | – (breaks precede targets in 11/12) |

**Robustness.**

| Sample | Random-shuffle p |
|---|---|
| Sweden and Finland dropped | 0.10 |
| Clear breaks only | 0.06 |
| Countries with a material loop | 0.40 (breaks about 5 years *before* events) |

**Reading.**
- **Clear credibility cases:** the US (break 1982; gain 0.60 → 0.08) and Japan (1975; 0.69 → 0.14).
- **Earlier breaks:** the UK, Belgium, France, Italy and Canada broke in 1974–78, before their policy turns. These breaks follow the first oil shock and the incomes policies and social pacts that responded to it.
- **Conclusion:** credibility explains part of the loop's end, not all of it.

## How this fits the literature

Most headline findings agree with recent work; the contribution is in how they are tested and combined.

| Topic | Existing research | What this analysis adds |
|---|---|---|
| Frequency of spirals | Spiral-type episodes since the 1960s across 30+ advanced economies were usually short-lived ([Alvarez et al., IMF 2022](https://www.imf.org/en/publications/wp/issues/2022/11/11/wage-price-spirals-what-is-the-historical-evidence-525073)) | Confirms this for the US and UK, and adds a test of whether the loop could sustain itself |
| Mechanism | A spiral is a catch-up process that lasts as long as the underlying scarcity ([Lorenzoni & Werning 2023](https://www.brookings.edu/articles/wage-price-spirals/)) | A formal threshold test (loop gain ≥ 1) with p-values by era |
| Wage-to-price pass-through | Close to zero in the US since the early 2000s ([Heise, Karahan & Şahin 2022](https://www.nber.org/papers/w27663)); lower in low-inflation regimes ([Bobeica et al., ECB 2019](https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2235~69b97077ff.en.pdf)) | Back to 1955 and for the UK; UK price-from-wages has recovered to about 0.55 since 2021 |
| 2021–23 | Mainly price shocks; labour-market tightness more persistent ([Bernanke & Blanchard 2024–25](https://www.nber.org/papers/w32532); [Haskel et al., BoE 2023](https://www.bankofengland.co.uk/-/media/boe/files/speech/2023/november/recent-uk-inflation-an-application-of-the-bernanke-blanchard-model-paper.pdf)) | Same conclusion from a different, reduced-form method |
| Unions | Lower bargaining power flattened the Phillips curve ([Ratner & Sim 2022](https://www.federalreserve.gov/econres/feds/who-killed-the-phillips-curve-a-murder-mystery.htm); [Stansbury & Summers 2020](https://www.brookings.edu/articles/declining-worker-power-and-american-economic-performance/)) | A horse race between density and the monetary regime: mixed results, so unions look like an amplifier |
| Policy rules | Pre-1979 Fed broke the Taylor principle ([Clarida, Galí & Gertler 2000](https://www.nber.org/papers/w6442)) | Replicated (0.81 before, 1.43 after); 2021–23 real rates as negative as the 1970s, yet no spiral |
| Controls | Nixon controls mostly reversed after decontrol ([Blinder & Newton 1981](https://www.nber.org/papers/w0279)); UK incomes-policy evidence mixed ([Henry & Ormerod 1978](https://ideas.repec.org/a/cup/nierev/v85y1978ip31-39_6.html)) | One consistent comparison across six policies: wage growth rebounded after five |
| Expectations | Anchored expectations predict successful disinflation ([Ari et al., IMF 2023](https://www.imf.org/en/publications/wp/issues/2023/09/13/one-hundred-inflation-shocks-seven-stylized-facts-539159)) | Sensitivity of US 10-year expectations to actual inflation fell from 0.43 to 0.05, while pay still follows expected inflation |

**Limits relative to the frontier:**
- Reduced-form regressions, not structural identification.
- Two countries only.
- No sector-level data.
- Expectations data start after the 1970s.

**Possible extensions:**
- An OECD panel using ICTWSS indexation and coordination variables.
- Time-varying coefficients.
- A services/goods split.
- Firm-survey expectations, to monitor the 2026 energy shock.

## Interpretation and caveats

- **A spiral is a regime, not a law.** Strong two-way pass-through shows up only when inflation expectations were unanchored and indexation was common. Examples are US COLAs and the UK's 1973–74 threshold agreements. Monetary policy also accommodated in those years.
- **These tests cannot separate a true spiral from common nominal drift.** With unanchored expectations or loose money, every nominal variable trends together with coefficients near 1. A gain near 1 in the 1970s is therefore *necessary* for a spiral but does not prove that wage bargaining *caused* the inflation. Oil shocks and monetary policy were first-order drivers.
- **Choice of measures.** Wage measures differ between the countries: US compensation per hour includes benefits, while UK AWE is weekly earnings. The UK quarterly earnings data before 1963 are partly interpolated from annual figures. The 2020 US wage spike is a composition effect: low-paid workers lost their jobs, which pushed up the average.
- **Precision.** Long-run multipliers are imprecise when inflation is highly persistent; see the wide 1955–82 confidence intervals. The episode analysis rests on few events.
- **Regime dates.** The breaks (1983, 2019) were chosen in advance, not estimated.

## Files

- `build_data.py`: builds `data/us_q.csv` and `data/uk_q.csv` from `data/raw`.
- `analysis.py`: runs all the tests, writing results to `results/` (CSV plus `summary.json`) and figures to `figures/`.
