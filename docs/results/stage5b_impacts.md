# Stage 5b results: when and where the 2023–24 deficits emerged, against impact reports by sector

First run: December 2026, CHIRPS v3 Final data, 1991–2020 base, produced by `python -m zdw.impacts`. Outputs (not committed): `data/processed/deficit_districts_2023_24.csv`, `deficit_provinces_2023_24.csv`, `impact_sectors_2023_24.csv` and `impact_sectors_2023_24.md`, which also lists every report.

Reports: the 20 impact-list reports checked by a person (coder FL). Each is compared, for each sector it reports, with the rainfall deficit in its own area: the districts it names; otherwise every district of the provinces it names; otherwise (national reports) all 116 districts. Crop and food-security reports use cropland rainfall; livestock, pasture and water reports use whole-district rainfall (methodology Section 7). "Visible" means the alert date for the month, the 3rd of the following month.

## What it shows

- **The deficit started in the south-west and spread north-east.** Western and Southern districts were below the 20th percentile from November 2023 (season-to-date); North-Western, Copperbelt and Eastern followed in January; Central, Lusaka, Luapula and Muchinga in February; Northern last, in March. By March, every province had at least 91% of its districts below P20.
- **It persisted longest where it started.** Western districts spent a median of 6 of the 7 months below P20, Southern 5; Northern and Luapula 2. Every district fell below P20 at some point, and 112 of 116 below P10.
- **The Upper Zambezi above Kariba was dry early:** below P20 visible from 3 December 2023 and below P10 from 3 February 2024, 6 of 7 months below P20.
- **The rainfall deficit led every sector's reports.** The first crop, food-security and water reports (4 March 2024, just after the 29 February declaration) came about 4 weeks after the deficit became visible nationally (median 3 February). The first livestock and pasture reports (early April) named south-western districts whose deficit had been visible since 3 December, about 17 weeks earlier. Across all reports, the deficit was visible a median of 13 weeks (crops, water) to 17–18 weeks (livestock, pasture) before publication.
- **Water reports trail the catchment by most:** a median of 21.0 weeks after the Upper Zambezi deficit became visible.
- **Reports that state an onset agree with the rainfall:** the earliest stated onsets are mid-January (R016, R039: crops) and 20–21 January (R002, R031: dry spells; R023: maize and water), when most of the south and west was already below P20.

## When and where the deficit emerged (cropland rainfall)

Share of districts with the 3-month (Oct-Nov: season-to-date) total below the 20th percentile:

| Province | Oct 2023 | Nov 2023 | Dec 2023 | Jan 2024 | Feb 2024 | Mar 2024 | Apr 2024 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Central | 0% | 8% | 0% | 0% | 75% | 100% | 100% |
| Copperbelt | 0% | 0% | 0% | 80% | 100% | 100% | 100% |
| Eastern | 0% | 0% | 14% | 79% | 100% | 93% | 79% |
| Luapula | 0% | 0% | 0% | 0% | 83% | 100% | 58% |
| Lusaka | 0% | 0% | 0% | 0% | 57% | 100% | 100% |
| Muchinga | 0% | 0% | 0% | 44% | 89% | 100% | 89% |
| North-Western | 0% | 9% | 36% | 100% | 100% | 91% | 82% |
| Northern | 0% | 0% | 0% | 0% | 42% | 100% | 58% |
| Southern | 0% | 85% | 31% | 54% | 100% | 100% | 100% |
| Western | 31% | 88% | 88% | 100% | 100% | 100% | 100% |

First month below P20, by province (median over districts; cropland rainfall), and how long it lasted:

| Province | Districts | Ever below P20 | Median first month | Median months below P20 | Median longest run | Ever below P10 |
| --- | --- | --- | --- | --- | --- | --- |
| Central | 12 | 12 | Feb 2024 | 3 | 3 | 12 |
| Copperbelt | 10 | 10 | Jan 2024 | 4 | 4 | 10 |
| Eastern | 14 | 14 | Jan 2024 | 4 | 4 | 14 |
| Luapula | 12 | 12 | Feb 2024 | 2 | 2 | 11 |
| Lusaka | 7 | 7 | Feb 2024 | 3 | 3 | 7 |
| Muchinga | 9 | 9 | Feb 2024 | 3 | 3 | 9 |
| North-Western | 11 | 11 | Jan 2024 | 4 | 4 | 11 |
| Northern | 12 | 12 | Mar 2024 | 2 | 2 | 9 |
| Southern | 13 | 13 | Nov 2023 | 5 | 4 | 13 |
| Western | 16 | 16 | Nov 2023 | 6 | 6 | 16 |

Upper Zambezi catchment above Kariba: below P20 visible from 2023-12-03, below P10 from 2024-02-03, 6 of 7 months below P20.

## Deficit against the first report, by sector

Weeks = report publication date minus the median date the deficit became visible in the report's area. Positive = the rainfall deficit showed first.

| Sector | Series | Reports | Sub-national | First report | Earliest stated onset | Weeks before first report | Median weeks before reports |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Crops (maize) | cropland rainfall | 18 | 7 | 2024-03-04 (R039) | 2024-01-11 | 4.3 | 12.8 |
| Food security | cropland rainfall | 17 | 8 | 2024-03-04 (R038) | 2024-01-11 | 4.3 | 13.9 |
| Livestock | whole-district rainfall | 5 | 3 | 2024-04-03 (R030) | - | 17.4 | 17.6 |
| Pasture | whole-district rainfall | 5 | 4 | 2024-04-02 (R031) | 2024-01-20 | 17.3 | 17.3 |
| Water | whole-district rainfall | 14 | 7 | 2024-03-04 (R038) | 2024-01-11 | 4.3 | 13.4 |

Water reports against the catchment: the catchment deficit was visible a median of 21.0 weeks before the water reports.

## Limits

- **Publication dates are late markers.** Impacts were usually under way before anyone wrote them up, so the weeks above are how far the rainfall led the *reports*, an upper bound on how far it led the impacts themselves.
- **Most reports are national.** 10 of the 20 name no province or district, so they are compared with all 116 districts. Only the district-level reports (R003, R004, R031) and the province-level ones locate an impact; they all point to the south-west.
- **Livestock and pasture rest on 5 reports each**, so read those rows as examples. No report gives livestock deaths by district or month.
- **Maize is not coded separately** from other crops; most crop reports cite the same national figure (about 1 million of 2.2 million ha lost), so they add dates, not independent estimates.
- **Early-warning reports are not included:** this compares impacts only. Their 25 draft rows still need checking for the lead-time analysis (Section 9).
