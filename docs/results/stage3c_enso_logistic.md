# Stage 3c results: a simple ENSO-informed model

First run: December 2026, CHIRPS v3 Final data to October 2026, 116 districts, 25 test seasons (2001–02 to 2025–26). The plan was fixed before any code or results (methodology Section 6, "Stage 3c plan"), and every result it lists is reported here. Produced by `python -m zdw.stage3c`; the raw outputs are `data/processed/stage3c_*.csv` (not committed).

> **Optimistic upper bound.** No archived Preliminary pentads were in place for this run, so Final data stands in for month *T−1* in every test season (Section 4). The "preliminary data only" subset is therefore empty.

## Answer

**Neither pre-registered test passed.** On December–March targets (11,600 district-months), the ENSO-informed model (3c-B) is no better than climatology, and no better than the same model without ENSO (3c-A). Under the plan's decision rule, ENSO-only models are dropped. A Stage 3d plan decides whether seasonal forecast hindcasts are worth the work.

| Test (December–March targets) | Estimate | 95% interval (season bootstrap) | Passes |
| --- | --- | --- | --- |
| **H1:** 3c-B Brier skill score against climatology | 0.007 | −0.021 to 0.038 | no |
| **H2:** Brier skill gained by adding ENSO (3c-B minus 3c-A) | 0.0015 | −0.024 to 0.029 | no |

## What the models learned

The ENSO coefficients have the expected signs and are stable across all 25 folds. Per standard deviation of the Niño 3.4 anomaly, on the log-odds scale (`stage3c_coefficients.csv`):

| Term | Mean | Range over folds |
| --- | --- | --- |
| Niño 3.4 anomaly (October, November and April targets) | −0.111 | −0.146 to −0.026 |
| × south-west | +0.079 | +0.047 to +0.143 |
| × December–March target | +0.289 | +0.241 to +0.341 |

So an El Niño raises the modelled chance of a dry month in December–March, more in the south-west, and lowers it at the edges of the season. The signal is real in direction but too small, compared with month-to-month noise, to improve the forecasts measurably over 25 seasons.

## Secondary results (not used for the decision)

Flags use the fixed cut-off of 0.30. Persistence and the always-flag floor are shown for comparison.

| Model | Subset | BSS (95% CI) | ROC AUC | F1 | Share flagged | Missed / false alerts | Persistence F1 | Always-flag F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3c-A | December–March | 0.005 (−0.001 to 0.011) | 0.561 | 0.000 | 0% | 2638 / 0 | 0.256 | 0.371 |
| 3c-B | December–March | 0.007 (−0.021 to 0.038) | 0.566 | 0.168 | 7.6% | 2342 / 582 | 0.256 | 0.371 |
| 3c-A | December–March, south-west | 0.009 (−0.000 to 0.020) | 0.567 | 0.000 | 0% | 1017 / 0 | 0.242 | 0.350 |
| 3c-B | December–March, south-west | −0.000 (−0.042 to 0.045) | 0.561 | 0.200 | 10.5% | 865 / 351 | 0.242 | 0.350 |
| 3c-A | December–March, rest of Zambia | 0.003 (−0.004 to 0.009) | 0.554 | 0.000 | 0% | 1621 / 0 | 0.265 | 0.385 |
| 3c-B | December–March, rest of Zambia | 0.011 (−0.010 to 0.036) | 0.575 | 0.144 | 5.5% | 1477 / 231 | 0.265 | 0.385 |
| 3c-A | all targets (October–April) | 0.000 (−0.004 to 0.005) | 0.533 | 0.000 | 0% | 4417 / 0 | 0.206 | 0.357 |
| 3c-B | all targets (October–April) | 0.002 (−0.015 to 0.022) | 0.547 | 0.112 | 4.3% | 4121 / 583 | 0.206 | 0.357 |
| 3c-A | case study 2023–24 | 0.014 | 0.547 | 0.000 | 0% | 293 / 0 | 0.413 | 0.530 |
| 3c-B | case study 2023–24 | 0.130 | 0.729 | 0.549 | 37.1% | 130 / 138 | 0.413 | 0.530 |

Paired differences, 3c-B minus 3c-A (`stage3c_paired.csv`):

| Subset | BSS difference (95% CI) | F1 difference (95% CI) |
| --- | --- | --- |
| December–March (primary) | 0.0015 (−0.024 to 0.029) | 0.168 (0.010 to 0.303) |
| December–March, south-west | −0.009 (−0.050 to 0.032) | 0.200 (0.018 to 0.350) |
| all targets | 0.002 (−0.013 to 0.020) | 0.112 (0.006 to 0.218) |

- **3c-A never reaches the 0.30 cut-off.** Its highest probability over all test rows is 0.288. Without ENSO, the logistic model stays close to climatology, which is why its BSS is near 0 with a narrow interval. It is better calibrated than the Stage 3 tree model (BSS −0.025), but adds almost nothing.
- **3c-B's flags are worse than persistence and the always-flag floor.** Its December–March F1 (0.168) is below persistence (0.256). The F1 gain over 3c-A only reflects that 3c-A flags nothing.
- **2023–24 looks good, but it's one season.** In the strongest El Niño of the case-study period, 3c-B reached a BSS of 0.130 and an AUC of 0.729. It missed 130 dry district-months against persistence's 172, with 138 false alerts against 172. Across all 25 seasons the gain disappears, so this can't be taken as skill.

## ENSO seasons in the test period

December–February mean Niño 3.4 anomaly against 1991–2020, with a ±0.5 °C phase (descriptive only; `stage3c_enso_seasons.csv`): **9 El Niño, 11 La Niña, 5 neutral** seasons. The strongest El Niño seasons were 2015–16 (+2.37 °C), 2023–24 (+1.71 °C) and 2009–10 (+1.48 °C).

## What this means

- **Alert levels stay observed-only.** The dashboard's model-risk label stays "context only, no skill in the backtest".
- **The ENSO signal is consistent but weak.** A district-month forecast built on it doesn't beat climatology over 25 seasons. That fits Stage 3b.
- **2023–24 doesn't show it works in strong El Niño years.** It's one season, and the plan did not test that question. Testing it would need its own written plan, fixed before running, for example restricted to seasons with a DJF anomaly of +1.0 °C or more. There are only three such seasons, so it would have very little power.
- **Next step:** a Stage 3d plan for seasonal forecast hindcasts (Copernicus or NMME). They carry more of the predictable signal than one ocean index. The plan should weigh their cost (shorter record from 1993, data access) against this result.
