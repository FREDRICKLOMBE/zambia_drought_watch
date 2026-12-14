# Stage 5 results: 2023–24 alerts against the declared drought districts

First run: December 2026, CHIRPS v3 Final data, replay from `python -m zdw.evaluate`, produced by `python -m zdw.validation`.

Validation label: 84 of 116 districts declared drought-affected (DMMU Food Security Drought Response Plan, April 2024, page 3 map; report R002). This is a weak label: it reflects the government's assessment of impacts, not rainfall alone, and it is one list among several (other sources give 84 of 117 or 89 districts).

Probability of detection (POD) = hits / declared districts. False alarm ratio (FAR) = false alerts / flagged districts. A false alert is a district that reached the level but was not declared.

| Level | Cut-off | Hits | Misses | False alerts | Correct negatives | POD | FAR | Median weeks before declaration (hits) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Watch | declaration (29 Feb 2024) | 59 | 25 | 4 | 28 | 0.70 | 0.06 | 8.1 |
| Watch | end of season (Apr 2024) | 84 | 0 | 32 | 0 | 1.00 | 0.28 | 3.7 |
| Warning | declaration (29 Feb 2024) | 39 | 45 | 2 | 30 | 0.46 | 0.05 | 3.7 |
| Warning | end of season (Apr 2024) | 84 | 0 | 28 | 4 | 1.00 | 0.25 | -0.4 |
| Alert | declaration (29 Feb 2024) | 18 | 66 | 1 | 31 | 0.21 | 0.05 | 3.7 |
| Alert | end of season (Apr 2024) | 79 | 5 | 22 | 10 | 0.94 | 0.22 | -0.4 |

Districts that reached Watch but were not declared, by province: Eastern 1; Luapula 12; Muchinga 4; North-Western 2; Northern 12; Western 1.

Read with care: the replay uses Final CHIRPS data (methodology Section 4), and the declared list was drawn up after the season with impact data, so a district can be dry without being declared, or declared for impacts the rainfall indicators do not capture.

## What it shows

- **By the declaration**, the Watch had already been issued in 59 of the 84 declared districts (probability of detection 0.70), a median of 8.1 weeks before 29 February 2024, with only 4 false alerts (false alarm ratio 0.06). Alerts issued by then were almost all correct, but most declared districts had not yet reached Warning (39) or Alert (18).
- **By the end of the season** every district reached Watch, including all 32 that were not declared, so late-season levels separate declared from undeclared districts poorly. The undeclared districts that reached Watch are mostly in Northern and Luapula (12 each); most of them reached it only after the declaration, which is why the Watch scores well at the declaration cut-off.
- **The follow-up ranking for February 2024** puts Zambezi, Sikongo, Shangombo, Nalolo, Mongu, Kalabo, Luampa and Senanga at the top. Five of these (Zambezi, Sikongo, Shangombo, Kalabo, Senanga) are among the six districts the IFRC DREF (report R031) named as most affected.
