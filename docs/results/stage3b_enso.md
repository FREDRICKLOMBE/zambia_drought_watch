# Stage 3b results: does Niño 3.4 add skill?

First run: December 2026, CHIRPS v3 Final data to October 2026, NOAA CPC Niño 3.4 (ERSSTv6) to November 2026, 116 districts. Produced by `python -m zdw.backtest --models rainfall,location,enso`. Results are an **optimistic upper bound**: Final data stands in for Preliminary (methodology Section 4).

## Answer

**No. Adding Niño 3.4 made the one-month-ahead flag worse.** The ENSO model's Brier skill score fell to **−0.109**, compared with −0.025 for the rainfall-only model. On the same district-months and resampled seasons, the Niño 3.4 features cost **0.083** in Brier skill score (95% CI −0.139 to −0.029). District location on its own changed nothing (−0.002). No variant beats the "always flag" floor, so none gives a usable flag.

## The three models

All three use the same 25 expanding-window folds, the same rainfall features known on the alert date, the same cut-off rule, and the same baselines. "Location" adds each district's area-weighted centre (latitude, longitude). "Niño 3.4" adds three features from month *T−2* and earlier: the anomaly in *T−2*, the mean anomaly over *T−4* to *T−2*, and the change from *T−4* to *T−2*. Anomalies are computed in each fold against the 30 seasons before the test season.

| Model | ROC AUC | BSS vs climatology (95% CI) | F1 (95% CI) | Flagged | Always-flag F1 | Beats baselines | Beats always-flag |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rainfall only (core) | 0.536 | -0.025 (-0.044 to -0.007) | 0.356 (0.315 to 0.397) | 95% | 0.357 | no | no |
| rainfall + district location | 0.533 | -0.026 (-0.047 to -0.007) | 0.357 (0.317 to 0.396) | 96% | 0.357 | no | no |
| rainfall + location + Niño 3.4 | 0.516 | -0.109 (-0.164 to -0.058) | 0.361 (0.320 to 0.399) | 90% | 0.357 | no | no |

## Paired differences

| Comparison | BSS difference (95% CI) | F1 difference (95% CI) |
| --- | --- | --- |
| rainfall + location + Niño 3.4 minus rainfall + district location | -0.083 (-0.139 to -0.029) | 0.004 (-0.004 to 0.013) |
| rainfall + location + Niño 3.4 minus rainfall only (core) | -0.084 (-0.141 to -0.032) | 0.004 (-0.005 to 0.016) |
| rainfall + district location minus rainfall only (core) | -0.002 (-0.006 to 0.002) | 0.000 (-0.004 to 0.005) |

## Why ENSO did not help

The relationship exists, but not at the scale this model predicts.

**Descriptive check (not a forecast test; it uses all seasons at once).** Across the 45 seasons from 1981–82 to 2025–26, the September–November Niño 3.4 anomaly correlates with the share of January–March district-months below the 20th percentile:

| Province | Correlation |
| --- | --- |
| Southern | 0.50 |
| Lusaka | 0.44 |
| Eastern | 0.41 |
| Western | 0.40 |
| Central | 0.31 |
| North-Western | 0.15 |
| Copperbelt | 0.10 |
| Luapula | 0.10 |
| Muchinga | 0.02 |
| Northern | −0.12 |

So El Niño goes with drier seasons in the south and centre, and has little effect in the north, as expected for southern Africa. But the link is not reliable year by year. In Southern Province, the share of January–March months below P20 was 0.72 in 2002–03, 0.64 in 2015–16, and 0.85 in 2023–24, yet 0.08 in 1987–88 and **0.00 in 1997–98**, one of the strongest El Niños on record. The average across all seasons is 0.20.

Three things work against the model:

1. **Few independent cases.** Niño 3.4 is one value per month for the whole country. Over 20–45 training seasons, the model sees only a handful of strong El Niño seasons, and a flexible model can memorise them instead of learning the general pattern. The large drop in skill is the signature of that overfitting.
2. **Wrong time scale.** ENSO shifts the odds for a whole season, mainly December–March. A single month's rainfall is much noisier than a season's total.
3. **Wrong place for half the country.** The effect is concentrated in the south and centre, so it adds noise for northern districts.

## 2023–24 replay: Alert lead time

| Model | Districts with an Alert | Before the declaration | Median weeks before |
| --- | --- | --- | --- |
| rainfall only (core) | 112 | 41 | -0.4 |
| rainfall + district location | 112 | 41 | -0.4 |
| rainfall + location + Niño 3.4 | 111 | 41 | -0.4 |

Alerts still depend on Warning conditions, which appeared around the declaration date. The ENSO model does not change when they are issued.

## What this means for the project

1. **No model flag in the alert levels.** Neither the rainfall-only nor the ENSO model gives a flag better than flagging every month. Alert, which needs Warning conditions *and* a model flag, adds nothing to Warning.
2. **Show ENSO as seasonal context, not as a trigger.** The correlations above, and the 2023–24 season, support telling users when a strong El Niño is under way, especially for southern and central districts. At the time of this run, Niño 3.4 was **+2.8 °C above normal in November 2026** (CPC's centred anomaly), a strong El Niño, during a season that started with 16 districts below the 20th percentile in October. The dashboard can say this plainly, alongside the official seasonal outlook (SARCOF / Zambia Meteorological Department), without presenting it as a district-level forecast.
3. **A seasonal model is a separate question.** Predicting whether a southern district's December–March total will be below normal, from the ENSO state in October, would match the scale of the signal. It would need its own pre-registered target and backtest; it is not a tweak to this model. These results must not be used to choose its design.

The variants were chosen and documented before the results were seen. No settings were changed after seeing them.
