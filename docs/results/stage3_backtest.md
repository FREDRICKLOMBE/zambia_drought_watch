# Stage 3 results: backtest and 2023–24 replay

> **Update (December 2026):** the alert levels now use observed rainfall only (methodology Section 7), following recommendation 2 below. The 2023–24 replay section was rerun with these levels on 15 December 2026; the backtest sections are unchanged.

First run: December 2026, CHIRPS v3 Final data to October 2026, 116 districts. Produced by `python -m zdw.backtest`; the raw outputs are in `data/processed/backtest_*.csv` and `replay_*.csv` (not committed).

> **Optimistic upper bound.** Archived Preliminary data exists only from January 2025, so Final data stands in for month *T−1* in every test season (methodology Section 4). Real-time results would be no better than these.

## Answer

**The rainfall-only one-month-ahead risk flag does not work.** It does not beat the baselines on the methodology's test (Section 6), and its flag is no better than flagging every month.

- Over 25 test seasons (2001–02 to 2025–26; 20,300 district-months; 4,417 events, 21.8%), the Brier skill score against climatology is **−0.025** (95% CI −0.044 to −0.007): the model's probabilities are slightly *worse* than always predicting the climatological rate.
- Its F1 of **0.356** beats persistence (0.206), but only because it flagged **95%** of district-months. Flagging every month scores **0.357**. The cut-off chosen on the validation seasons was between 0.01 and 0.15 in every fold, which means the model could not separate dry months from others, so maximising F1 meant flagging nearly everything.
- Discrimination is close to chance: ROC AUC **0.536** (0.5 = none), and the precision–recall area **0.236** against an event rate of 0.218.

This is not a coding error. The feature for target *T* is the rainfall of *T−1* exactly (checked), and the leakage test confirms that no future rainfall reaches a prediction. On the 2023–24 fold's training data, every single rainfall feature carries only a trace of information about next month: ROC AUC between 0.51 and 0.55, in the expected direction (drier recent months → slightly more dry months ahead). A logistic regression on the same features reached an AUC of about 0.60 for that one season, which is still weak. Next month's rainfall in Zambia depends little on recent rainfall; seasonal predictability in southern Africa comes mainly from ENSO.

## Metrics

Model F1 and Brier skill score (BSS) with 95% intervals from a bootstrap over whole seasons. "Beats baselines" requires both intervals to be above 0 (F1 difference vs persistence, and BSS).

| Subset | Seasons | Events | Model F1 (95% CI) | Persistence F1 | BSS (95% CI) | Missed (model / persistence) | False alerts (model / persistence) | Beats baselines |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all test seasons | 25 | 4417 | 0.356 (0.315 to 0.397) | 0.206 | -0.025 (-0.044 to -0.007) | 198 / 3554 | 15034 / 3090 | no |
| without October targets | 25 | 3584 | 0.340 (0.284 to 0.395) | 0.229 | -0.029 (-0.049 to -0.009) | 197 / 2721 | 12976 / 3090 | no |
| early folds (2001-02 to 2005-06) | 5 | 877 | 0.359 (0.292 to 0.419) | 0.249 | -0.052 (-0.080 to -0.015) | 11 / 669 | 3084 / 583 | no |
| later folds (2006-07 onwards) | 20 | 3540 | 0.356 (0.307 to 0.403) | 0.195 | -0.018 (-0.039 to 0.001) | 187 / 2885 | 11950 / 2507 | no |
| case study 2023-24 | 1 | 293 | 0.530 | 0.413 | -0.007 | 0 / 172 | 519 / 172 | no |

## 2023–24 replay

Alerts issued on the 3rd of each month from October 2023 to April 2024, using observed conditions at the end of the previous month (1991–2020 base). Levels come from observed rainfall only (methodology Section 7); the model risk from the 2023–24 fold is kept as context and does not change them. Weeks are before the national drought emergency declared on 29 February 2024 (negative = after). Rerun 15 December 2026 (`python -m zdw.evaluate`).

| Level | Districts reaching it | Before the declaration | Median weeks before |
| --- | --- | --- | --- |
| Watch | 116 | 63 | 3.7 |
| Warning | 112 | 41 | −0.4 |
| Alert | 101 | 19 | −0.4 |

- **Watch:** in 63 of 116 districts a three-month (or season-to-date) total below the 20th percentile was visible before the declaration, a median of 3.7 weeks ahead. The first levels were issued on 3 November 2023, straight at Warning, in five Western districts (Sioma, Shangombo, Nalolo, Sikongo, Mongu), whose October rain was already below the 10th percentile; the same five reached Alert on 3 December. Southern followed with the 3 December alerts.
- **Warning** conditions (below P10, two months below P20, or a 20-day December–February dry spell) appeared around the declaration, before it in 41 districts. Alerts are issued monthly, so February's dry spell first shows in the alert of 3 March; a dashboard that updates with each pentad would show it earlier.
- **Alert** (two or more Warning conditions) was reached in 101 districts, 19 before the declaration. With the old levels, which let the model flag raise the level, Alert matched Warning almost everywhere; with observed-only levels it now separates the most severe districts.

## Reliability

| Predicted probability | Mean predicted | Observed frequency | n |
| --- | --- | --- | --- |
| 0.0-0.1 | 0.068 | 0.173 | 1730 |
| 0.1-0.2 | 0.158 | 0.208 | 9685 |
| 0.2-0.3 | 0.236 | 0.237 | 7036 |
| 0.3-0.4 | 0.339 | 0.223 | 1267 |
| 0.4-0.5 | 0.441 | 0.255 | 381 |
| 0.5-0.6 | 0.543 | 0.275 | 142 |
| 0.6-0.7 | 0.639 | 0.244 | 41 |
| 0.7-0.8 | 0.730 | 0.538 | 13 |
| 0.8-0.9 | 0.826 | 0.200 | 5 |

The model is overconfident at both ends: months it gave under 10% happened 17% of the time, and months it gave 40–70% happened about 25% of the time, close to the overall rate.

## What this means for the project

1. **Monitoring works; rainfall-only forecasting does not.** The dashboard should lead with the observed indicators (deficits, duration, dry spells), which gave a median of about a month's warning in 2023–24.
2. **The Alert level depends on a model flag with no skill.** Until a model shows skill, Alert adds nothing to Warning. Options: drop Alert, show the model only as experimental, or replace the flag with a forecast that has skill.
3. **Next modelling step:** the Niño 3.4 extension in Section 5, reported as a separate model. ENSO is the main known source of seasonal rainfall predictability in southern Africa, and 2023–24 was an El Niño year. It must be judged by the same rules, including the always-flag floor.
4. **Methodology fix made with this run:** Section 6 now requires reporting the always-flag F1, because the original F1-vs-persistence rule can be passed by flagging everything.
