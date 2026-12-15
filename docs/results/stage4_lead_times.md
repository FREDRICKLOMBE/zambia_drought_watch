# Stage 4 results: 2023–24 alerts against early warnings and impact reports

Final run: 15 December 2026, all 46 included reports checked by a person (20 impact, 26 early warning; no drafts), replay with observed-only alert levels (methodology Section 7). Produced by `python -m zdw.timeline`; outputs (not committed) in `data/processed/report_timeline.csv`, `report_lead_times.csv` and `report_timeline_summary.md`. The sector-by-sector comparison is in `stage5b_impacts.md`, and the score against the declared districts in `stage5_validation.md`.

## National timeline

| Milestone | Date | Weeks before the 29 Feb 2024 declaration | Source |
| --- | --- | --- | --- |
| First regional El Niño warning | 1 Oct 2023 | 21.6 | R049 FEWS NET (does not name Zambia as dry) |
| First warning naming Zambia | 5 Oct 2023 | 21.0 | R109 GEOGLAM (drier Oct–Dec forecast for central Zambia) |
| First rainfall level (Warning, 5 Western districts) | 3 Nov 2023 | 16.9 | replay |
| First Alert (the same 5 districts) | 3 Dec 2023 | 12.6 | replay |
| Earliest stated onset of the dry spell | 11 Jan 2024 | 7.0 | R016 USDA, R039 UN |
| First impact reports published | 4 Mar 2024 | −0.6 | R038 UNICEF, R039 UN |

So the sequence was: forecasts of a dry El Niño season in October; observed deficits in the south-west from November; a dry spell the reports date to mid-January; the declaration on 29 February; and the first impact reports in the days after it.

## District lead times

83 of 116 districts (the 7 provinces named in the reports) can be compared. 13 districts are named directly in a report (R003, R004, R031), but province-level reports came first for every district, so each district's first report is a province mention. Lead time = first report date − first alert date, in weeks; positive means the alert came first.

| Alert level | Districts | Publication date: alert first | Median lead (weeks) | Stated onset: alert first | Median lead (weeks) |
| --- | --- | --- | --- | --- | --- |
| Watch | 83 | 79 | 4.3 | 33 | −3.3 |
| Warning | 83 | 73 | 0.1 | 20 | −7.4 |
| Alert | 78 | 56 | 0.1 | 8 | −7.4 |

By province (Watch, publication date): Southern and Western 13.1 weeks ahead; Copperbelt, Eastern and North-Western 4.3; Central and Lusaka 0.1.

## What it shows

- **Against when information was published, the rainfall levels came first almost everywhere:** a Watch preceded the first report in 79 of 83 districts, by a median of 4.3 weeks, and by 13 weeks in Southern and Western, where the deficit started.
- **Against the onset dates the reports give, most levels came later.** One report, R016 (USDA, published in June), dates the dry spell to mid-January for all 7 provinces, so it sets the date for every district. A monthly alert built from completed months cannot flag a dry spell that started on 11 January before the 3 February issue, so the onset comparison is a test the method cannot pass by design. It confirms that the deficit was real when the reports say it began, not that the alert was late in practice. Only Southern and Western reached Watch before the stated onset (5.6 weeks).
- **Early warnings beat both:** forecasts naming Zambia appeared from early October, about a month before the first observed deficit. They were regional and probabilistic. The rainfall levels turn them into a district list.
- **The validation agrees:** by the declaration, the Watch had been issued in 59 of the 84 declared districts (probability of detection 0.70, false alarm ratio 0.06), a median of 8.1 weeks ahead (`stage5_validation.md`).

## Limits

- Most report dates are publication dates, which lag the impacts.
- District lead times rest on province mentions, so all districts in a province share one report date.
- The replay uses Final CHIRPS data. Preliminary data, available in real time, would have given similar but not identical levels (methodology Section 4).
