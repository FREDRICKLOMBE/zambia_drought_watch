# Historical one-month-ahead risk-flag evaluation

## Result

The rainfall-only one-month-ahead classifier did not beat the climatology baseline in probabilistic skill and produced an almost always-on flag. Over 25 expanding-window test seasons (2001–02 through 2025–26; 20,300 district-months; 4,417 below-P20 events), the Brier skill score against climatology was **−0.025** (95% season-bootstrap interval −0.044 to −0.007). ROC AUC was 0.536. The negative Brier skill means the probabilities were worse than the climatological probability reference.

| Method | Result | Missed events | False alerts | Timing |
|---|---|---:|---:|---|
| Rainfall-only model | F1 0.356; flags 95% of district-months; BSS vs climatology −0.025 | 198 | 15,034 | Target is next month, a nominal one-month lead; 95% flag rate provides no selective district follow-up list. |
| Persistence baseline | F1 0.206 | 3,554 | 3,090 | Reactive reference; fewer false alerts but many more misses. |
| Climatology | Brier probability reference | Not reported as a binary flag | Not reported as a binary flag | No event-level lead time is defined for this probability baseline. |

F1 for the model is slightly above persistence only because the model flags almost every district-month. The always-flag F1 is 0.357, effectively the same as the model’s 0.356. The 2023–24 fold alone had model F1 0.530 versus persistence 0.413, but the model flagged every district-month, generated 519 false alerts, and had BSS −0.007; one season does not establish skill.

## ENSO-logistic extension

For December–March targets, the ENSO-logistic model had Brier skill 0.007 against climatology (95% interval −0.021 to 0.038). The Brier-skill gain over the same logistic model without ENSO was 0.0015 (−0.024 to 0.029). Neither pre-registered test passed. At the fixed 0.30 threshold, ENSO-logistic missed 2,342 events and produced 582 false alerts; the rainfall-only logistic version missed 2,638 and produced no false alerts because it flagged nothing. The apparent 2023–24 single-season improvement is not supported across the 25-season test.

## Planning use

Keep model probabilities and ENSO as labelled context only. Use observed warehouse rainfall levels and persistence for monitoring and district triage, then verify crop condition, fodder stocks, livestock condition and water-point levels in the field. The warehouse’s observed Watch reached 59 of the 84 declared drought districts by 29 February 2024 (25 misses, 4 false alerts; median 8.1 weeks before declaration among hits). This is a weak declaration-list validation, separate from forecast evaluation. In the report timeline, observed Watch preceded checked report publication in 79 of 83 comparable districts by a median 4.3 weeks; this is lead over publication, not over impact onset.

## Limits

Final CHIRPS data stands in for unavailable archived Preliminary data, making historical results an optimistic upper bound. The monthly model target is below the district calendar-month P20, not an agricultural or water impact. Climatology is a probability baseline, so the project does not report binary misses, false alerts or lead time for it. Source: `docs/results/stage3_backtest.md`, `docs/results/stage3c_enso_logistic.md`, and `docs/results/stage4_lead_times.md`.
