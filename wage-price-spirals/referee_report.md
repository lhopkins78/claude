# Simulated journal review: "Unwound: The Rise and Fall of the Wage-Price Loop"

*A simulated review written to stress-test the analysis, in the style of a general-interest economics journal (top-5 / AER-tier). The referees are hypothetical and so are their views. Each criticism is tied to what the code in this repository actually does.*

---

## Editor's decision letter

**Decision: Reject and resubmit (top-5 journal); major revision (field journal such as AEJ: Macroeconomics, JME, JMCB, or Economic Policy).**

The question is important and the data effort is impressive. The paper covers 70 years of US and UK data, a 13-country panel, union and bargaining data, policy rules, controls episodes, survey and firm expectations, and a full replication package. All three referees value the breadth, the transparency and the "loop gain" framing.

All three also share one central concern: **the paper does not identify a feedback loop.** It measures co-movement between wages and prices and multiplies two reduced-form long-run coefficients together. Both coefficients are contaminated by the same common shocks, especially oil, import prices and monetary policy. When inflation is near a unit root, those long-run coefficients are close to 1 by construction. The headline test ("loop gain ≥ 1") therefore lacks both a clear theoretical foundation and valid inference.

Two further concerns are shared:
- The paper's breadth works against it. It runs many tests on different wage measures and samples, and several verdicts flip with the measure (UK 0.80 vs 0.60).
- Some conclusions are stated more strongly than the evidence allows. "Credibility broke it" and "UK services is where a spiral would start" are the main examples.

A resubmission should do three things:
1. Ground the threshold in a model and estimate the loop with identified shocks.
2. Use one consistent measurement framework with proper inference.
3. Narrow the paper to the two or three results that survive.

---

## Referee 1: empirical macroeconomics and time-series econometrics

### Summary
The paper defines a spiral as a loop gain θ_w·θ_p ≥ 1. Each θ is the long-run multiplier from a single-equation ADL(4) estimated by OLS. The main US/UK results are:
- **1955–82:** the paper finds 1.12 for the US and 0.80 for the UK, and cannot reject a gain of 1.
- **1983–2019:** the paper finds 0.12 and 0.34, and rejects a gain of 1.
- **Extensions:** a VAR, rolling and Kalman time-varying estimates, and a 13-country panel.

### Major comments

**1. The loop gain is not identified.**
- Both ADL equations include the *contemporaneous* value of the other variable (`X[f"{x}_l0"] = df[x]` in `passthrough`). The wage equation therefore loads on current inflation, and the price equation loads on current wage growth.
- This is a simultaneous system estimated equation by equation with OLS. Any common shock enters both coefficients, and the product θ_w·θ_p counts the same co-movement twice. Examples are an oil shock, a devaluation (UK 1967, 1976, 1992), a VAT change (UK 1979: 8%→15%) or a monetary expansion.
- The headline 1955–82 US estimate of θ_p = 1.80 is a warning sign. It is implausible as a structural wage-to-price pass-through, and it is what simultaneity plus near-unit-root persistence would produce.
- **Requested:**
  - Estimate the loop in a structural system: an SVAR or a Bernanke–Blanchard-style system.
  - Identify it with external instruments. Candidates are oil supply news shocks (Känzig 2021) or Baumeister–Hamilton oil shocks, Romer–Romer or high-frequency monetary shocks, and VAT or administered-price changes.
  - Define the loop gain as a property of the *structural* system, for example the share of the response to a wage shock that is due to the price response, or a counterfactual that switches off one channel. Do not define it as the product of two reduced-form multipliers.

**2. The threshold "gain ≥ 1" has no theoretical foundation, and under nominal homogeneity it is close to a tautology.**
- In any system without money illusion, a permanent change in trend inflation eventually moves wages and prices one-for-one. With accommodative policy and unanchored inflation, long-run multipliers near 1 are what *any* nominal system produces, whether or not there is a wage-price spiral.
- The paper acknowledges this in its caveats but still treats "cannot reject 1" as evidence that a spiral was possible.
- **Requested:**
  - Derive the threshold from a model, for example a two-equation wage/price block with a policy rule, as in Lorenzoni–Werning.
  - Show what the empirical counterpart of "self-sustaining" is once policy and expectations are endogenous. Stability is a property of the whole system's eigenvalues, including the policy rule. It is not a property of the product of two single-equation coefficients.
  - The paper reports the largest VAR root (UK pre-1983: 1.03). That number is closer to the right object, and it deserves to be central, with proper inference.

**3. Inference near a unit root is invalid.**
- The long-run multiplier b/(1−ρ) is ill-conditioned when ρ → 1, which is exactly the 1970s. Delta-method standard errors are unreliable here.
- The product's variance also *assumes the two equations are independent* (`sg = sqrt((tp*sw)^2 + (tw*sp)^2)`). They are not: they share regressors and shocks.
- The reported p-values for H₀: gain ≥ 1 are therefore not trustworthy, and the main "cannot reject" verdicts rest on them.
- **Requested:**
  - Estimate both equations jointly (SUR or a VAR).
  - Use bootstrap-after-bootstrap or Bayesian posteriors for the gain.
  - Report weak-identification-robust intervals for long-run multipliers (e.g. Müller–Watson style, or grid-based Anderson–Rubin-type sets).

**4. The sample splits are imposed, not estimated.**
- The 1983 and 2019 breaks are chosen in advance, and the UK evidence (a break in the 1990s) shows the choice matters.
- **Requested:**
  - Run Bai–Perron or Andrews–QLR break tests on the wage and price equations.
  - Report the estimated break dates with confidence intervals.

**5. The time-varying-parameter model is ad hoc.**
- The Kalman model fixes the slope's drift at 0.03 a quarter because maximum likelihood collapses to zero. Calibrating drift is not unusual, but the result is then largely determined by an assumption.
- The model also regresses year-on-year rates on last quarter's year-on-year rate, so the regressand and regressor share three of their four quarters. That builds in correlation mechanically.
- **Requested:**
  - Use a standard TVP-VAR with stochastic volatility (Primiceri 2005; Cogley–Sargent 2005) on quarterly growth rates, with priors on the drift and sensitivity to those priors.
  - Stochastic volatility matters here: the 1970s had far larger shocks, and constant variance biases time variation in the coefficients.

**6. Omitted variables: energy, import prices, exchange rates and tax changes.**
- The equations control only for unemployment.
- The 1970s were dominated by two oil shocks, and the UK by sterling crises and large VAT changes. Without import-price and energy terms, θ_p absorbs cost shocks unrelated to wages.
- **Requested:** add import price inflation, energy prices and dummies for VAT and indexation policies as exogenous regressors, and show how the gains change.

**7. A measurement problem in the US CPI (important for the 1970s).**
- Before 1983, CPI-U measured homeownership costs using *mortgage interest rates*. When the Fed raised rates, measured CPI inflation rose mechanically.
- This contaminates exactly the comparison the paper cares about: the 1970s vs after 1983, and Volcker-era policy.
- **Requested:** re-run with CPI-U-RS (research series), CPI excluding shelter, or the PCE price index (FRED `PCEPI`, from 1959).

### Minor comments
- **ADL lag length** is fixed at 4. Choose it by information criteria and show robustness to 2 and 8.
- **Slack measure.** Unemployment is the only slack measure. After 2020, vacancies per unemployed person (v/u) is the preferred measure (Ball–Leigh–Mishra 2022; Benigno–Eggertsson 2023), and the Phillips curve may be non-linear in tight markets. A state-dependent loop, stronger when v/u > 1, would be a natural and novel test.
- **Granger tests** use 4 lags with HAC errors. Report bootstrap p-values given the persistence of the series.
- **Rolling-window estimator.** Figure 2's rolling estimator differs from the table's ADL. Two estimators for one concept will confuse readers; use one.
- **Composition effects.** The 2020 US wage spike is a composition effect and should be removed (e.g. with the Atlanta Fed Wage Growth Tracker or the ECI) rather than flagged in a caption.

---

## Referee 2: labour economics and wage-setting institutions

### Summary
The paper asks whether unions explain the loop and concludes they "shape it but don't start it". It draws on US/UK interaction regressions and a 13-country panel using ICTWSS union density and bargaining coverage. The panel finds that higher density goes with less wage indexation but more price pass-through.

### Major comments

**1. The institutional variables are slow-moving, endogenous and collinear with trends.**
- US union density falls almost linearly from 1960. Any interaction with density is a trend interaction.
- Density also responds to inflation: real-wage erosion raised membership in the 1970s.
- **Requested:**
  - Use plausibly exogenous variation. Options are US *state* panels (state CPI and wages are available from 1976–) with state union density and right-to-work law changes (Ratner–Sim use state variation), and UK legislative changes (the 1980, 1982 and 1984 Employment Acts) as event studies.
  - Include country-specific trends in the panel interactions.

**2. Inference with 13 clusters is unreliable.** Cluster-robust standard errors with 13 clusters over-reject. Use wild cluster bootstrap (Cameron–Gelbach–Miller 2008) or randomisation inference.

**3. The key institutional variables are missing.**
- The 1970s loop ran through *indexation*: US contracts with cost-of-living clauses (COLAs, about 60% of major-contract workers by 1977), UK threshold agreements in 1973–74, Italy's scala mobile, and Belgium's automatic indexation (still in force).
- Bargaining *coordination* is the Calmfors–Driffill variable the paper cites. Density and coverage are poor proxies for both.
- **Requested:**
  - Obtain the full ICTWSS database (variables Coord, Type, Ext, and indexation where available).
  - For the US, use BLS data on COLA coverage in major contracts. This is the most direct test of the mechanism the paper describes.

**4. The union findings contradict each other and need reconciling.**
- US/UK: density raises wage pass-through. Panel: density *lowers* it. Cross-section: coverage raises the gain, but density changes don't predict gain changes.
- The paper interprets these through Calmfors–Driffill without testing that model. That model predicts a *hump shape* in centralisation, not a monotone effect of density.
- **Requested:** a coordination × density specification, or groups of countries by bargaining regime, together with an explicit test of non-monotonicity.

**5. The panel wage measure is too narrow.**
- Manufacturing hourly earnings now cover around 10% of employment in most countries, and manufacturing was where import competition cut pass-through.
- Using it for a test about the *economy-wide* loop and about unions mixes sectoral composition with institutions.
- The UK verdict flips between measures (0.80 vs 0.60). That should be treated as a finding about measurement fragility, not footnoted.
- **Requested:** use compensation per employee from national accounts (OECD Economic Outlook, annual from 1960 for most countries) and show the panel is robust to it.

**6. The pre-1983 panel samples are too short for four countries.** Denmark, the Netherlands, Norway and Sweden start in 1970–72 (42–51 quarters). Their "gain rose" results are uninformative and should be dropped or shown separately, not counted in "fell in 9 of 13".

### Minor comments
- **Germany.** The West German unemployment splice (registered unemployment until 1991, then the Economic Outlook) has a level break. Check that it doesn't drive Germany's estimate.
- **CPI seasonality.** Seasonality is removed by subtracting quarter means within each decade. Use X-13 or seasonally adjusted CPI where available.
- **Incomes policies.** The incomes-policy section uses before/during/after means with no counterfactual. A synthetic-control comparison across the panel, or including the policy-period dummies in the wage equation (Henry–Ormerod style), would give an estimate of the effect rather than a description.

---

## Referee 3: monetary policy and expectations

### Summary
The paper argues that central bank credibility, not the level of rates, controls or unions, broke the loop. The evidence is:
- real rates in 2021–23 as negative as in the 1970s, without a spiral;
- the fall in the sensitivity of US 10-year expectations to actual inflation (0.43 to 0.05);
- firm surveys showing weak pay catch-up and long-term expectations above target.

### Major comments

**1. "Credibility broke it" is a residual explanation, not a tested one.** The paper rules out rates, controls and unions (imperfectly), and assigns the remainder to credibility. To test it directly:
- Use measured changes in credibility: central bank independence indices (Garriga 2016; Romelli 2022), inflation-targeting adoption dates across the 13 countries, and the UK's 1992 and 1997 regime changes. Run a panel event study of the loop gain around these dates.
- Use the cross-country staggered adoption of inflation targeting (with modern difference-in-differences estimators: Callaway–Sant'Anna, Sun–Abraham). This is the natural design, and the panel already exists.

**2. The anchoring measures are mechanically linked to inflation or poorly identified.**
- The Cleveland Fed 10-year series (`EXPINF10YR`) is a *model* estimate built from Treasury yields, inflation swaps, survey forecasts *and realised inflation*. Its low sensitivity partly reflects the model's structure.
- Regressing expectation *levels* on inflation *levels* with persistent series gives spurious or inflated coefficients.
- **Requested:**
  - Use the standard anchoring test: regress *changes* in long-horizon expectations on inflation *surprises* or macro news (Gürkaynak, Sack and Swanson 2005; Beechey, Johannsen and Levin 2011).
  - Use the Survey of Professional Forecasters' 10-year CPI expectations (from 1991; the Livingston Survey from 1946 covers the 1970s), and the UK's 5-year, 5-year-forward breakevens.
  - Most importantly, find an expectations measure that covers the *1970s*, so the de-anchoring and re-anchoring can actually be observed. The Livingston Survey does this for the US.

**3. The Taylor-rule estimates use realised, not expected, inflation and are estimated by OLS.** Clarida–Galí–Gertler use forward-looking GMM with real-time data. Use Greenbook or SPF forecasts, real-time data (Orphanides 2001) and IV. The UK should be estimated from 1992 rather than left out.

**4. The policy-stance argument needs ex ante real rates.** The real rate is the policy rate minus *realised* CPI. Use the policy rate minus *expected* inflation (Michigan, SPF), since that is what matters for behaviour. The 2021–23 comparison may change materially, because expected inflation was far lower than realised.

**5. The firm-survey results are based on one episode and are overstated.**
- **One episode.** The UK "loop in firms' plans" uses 57 monthly observations from one episode (2022–26), regresses persistent levels on levels, and uses aggregate means. Its variation is essentially one hump.
- **The "plans become outcomes" test is mechanically favourable.** Both series are the same firms' answers about overlapping 12-month windows.
- **Requested:**
  - Present these as descriptive monitoring evidence, not as tests.
  - If possible, apply for DMP or SoFIE microdata to test the mechanism at firm level (cf. the 2025 NBER firm-expectations paper the authors cite).
  - Compare firms' long-term expectations with households' and forecasters' on the same dates, so "looser than markets suggest" is a like-for-like statement.

**6. The UK services result is presented beyond what the evidence supports.**
- A gain of 0.69 with SE 0.26 and p = 0.12 is a failure to reject, with low power. It is not evidence that a spiral is possible.
- Services CPI includes rents, administered prices and tax-driven jumps (tuition fees in 2012, VAT changes, the energy price cap is in goods but utilities spill over).
- The wage measure is economy-wide AWE, not services pay.
- **Requested:**
  - Use services pay (AWE by sector is available from 2000).
  - Exclude rents and administered prices.
  - Report a power calculation, then rephrase the verdict to "cannot be ruled out with these data".

### Minor comments
- **Specification count.** Many specifications are reported across sections. Add a specification-curve or robustness table for the headline gains, with all wage measures, price measures, lag lengths and samples in one figure, so readers can judge how fragile the results are.
- **Pre-registration.** The 2026 energy shock offers a real out-of-sample test. A short pre-registered prediction for the next 4–8 quarters would be a distinctive contribution.

---

## Synthesis: key revisions, prioritised

| # | Revision | Addresses | Feasibility here | Expected effect on conclusions |
|---|---|---|---|---|
| **1** | **Identify the loop structurally.** Use an SVAR or local projections with external instruments (oil supply shocks, monetary shocks, VAT changes), and define the loop gain from the structural system. Put the system eigenvalue at the centre, with bootstrap bands. | R1.1, R1.2, R1.6 | Medium. Oil-shock series (Känzig) and Romer–Romer shocks are public, but need extra data hosts. | High. This could overturn or confirm the 1970s "spiral possible" verdicts. |
| **2** | **Fix the inference.** Estimate the equations jointly (SUR/VAR) and use bootstrap or Bayesian intervals for the gain that remain valid near a unit root, without assuming the equations are independent. | R1.3 | High: can be done with current data. | Medium. The 1970s intervals widen, and "cannot reject" becomes less informative. |
| **3** | **One measurement framework plus a specification curve.** Use PCE or CPI-U-RS for the US (fixing the pre-1983 mortgage-interest problem), economy-wide compensation for the panel, and the same samples throughout. Show all variants in one robustness figure. | R1.7, R2.5, R3 minor | High (`PCEPI`, Economic Outlook compensation via OECD). | Medium–high. The UK verdict, and possibly the US 1970s verdict, may shift. |
| **4** | **Estimate the break dates and replace the ad hoc time-varying model.** Use Bai–Perron or QLR breaks, and a TVP-VAR with stochastic volatility. | R1.4, R1.5 | Medium (a Bayesian TVP-VAR takes real compute but is doable). | Medium. Should firm up the US-early/UK-late timing claim. |
| **5** | **Test credibility directly.** A staggered difference-in-differences across the 13-country panel around inflation-targeting adoption and central bank independence reforms, plus anchoring tests on expectation *changes* versus surprises, using SPF and Livingston to cover the 1970s. | R3.1, R3.2 | Medium (IT dates are known; Philly Fed SPF/Livingston needs one more host). | High. Turns the central claim from a residual into a tested result. |
| **6** | **Measure indexation directly.** Use US COLA coverage (BLS), ICTWSS coordination and indexation, state-level union panels, and wild cluster bootstrap. | R2.1–R2.4 | Low–medium (full ICTWSS and BLS COLA history need manual sourcing). | Medium. Clarifies the union result, which is currently contradictory. |
| **7** | **Add controls and slack.** Import and energy prices, VAT and incomes-policy dummies, v/u as slack, and a state-dependent loop (tight versus slack labour markets). | R1.6, R1 minor | High. | Medium. Likely lowers the 1970s gains; the state-dependence test could be a new finding. |
| **8** | **Narrow and soften the claims.** Restate services and firm-survey results as descriptive or monitoring evidence, with power calculations. Reconcile the contradictory union results. Cut sections that don't feed the main argument. | R3.5, R3.6, editor | High. | Presentation. Improves credibility with referees. |
| **9** | **Real-time and forward-looking policy rules.** Use ex ante real rates, GMM rules with forecasts, and a post-1992 UK rule. | R3.3, R3.4 | Medium. | Low–medium. |
| **10** | **Out-of-sample test on the 2026 shock.** Publish a dated prediction for the next 4–8 quarters. | R3 minor | High. | New contribution, low cost. |

### Suggested repositioning
- **The core paper.** As it stands this is a strong policy or field-journal paper (Economic Policy, JMCB, AEJ: Macro) once revisions 2, 3, 7 and 8 are done.
- **For a top-5 journal.** Revisions 1 and 5 are essential: a structurally identified loop plus a credible research design for the credibility channel (the staggered adoption of inflation targeting is the most promising). The narrative would then be: *"Wage-price loops were rarely self-sustaining; where they were, it was because policy lacked credibility; inflation targeting causally weakened them."*
- **Cut or move to an appendix:** the controls episodes, the Granger tables and the firm-survey "loop" (keep as monitoring evidence).
