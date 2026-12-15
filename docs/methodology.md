# Methodology decisions

This file records the rules the pipeline must follow, so results can be reproduced and reviewed. Change a rule here before changing it in code.

## 1. Spatial units

- **District boundaries:** geoBoundaries Zambia ADM2 (gbOpen, 2020). This dataset has 116 districts (checked against the geoBoundaries API, November 2026). Do not mix boundary editions or sources.
- **Provinces:** geoBoundaries district files do not usually include a province field. Assign each district to a province from geoBoundaries ADM1, with a spatial join on each district's representative point (a point guaranteed to lie inside the district; a centroid can fall outside a concave district). ADM1 comes from a different source (Zambia Data Hub) than ADM2 (GRID3), so also record the share of each district's area inside its assigned province, and review any district below 90%. Then check that the result has 10 provinces and 116 districts.
- **Name crosswalk:** a table (planned at `data/reference/district_name_crosswalk.csv`) will map each boundary name to the spellings found in reports (for example, variants of Shang'ombo and Chienge). Every coded report links to districts through this table.
- **Aggregation:** for each district, calculate two rainfall values:
  - an **area-weighted** mean over the whole district
  - a **cropland-weighted** mean, using the ESA WorldCover 2021 (v200) cropland class (class 40)

  Use the cropland-weighted value for agricultural alerts. Keep the area-weighted value for water and pasture context.
- **Cropland weights:** for each CHIRPS cell (0.05°), the weight is the fraction of its 10 m WorldCover pixels classed as cropland, multiplied by the fraction of the cell inside the district.
- **Fallback rule:** use the area-weighted value instead, and set `cropland_fallback = true`, if either condition holds:
  - fewer than **5** CHIRPS cells in the district have a cropland fraction of at least 1%, or
  - the cropland weight is concentrated in fewer than **10 effective cells**. The effective number of cells is *(Σw)² / Σw²*, where *w* is each cell's cropland weight. It equals the number of cells when the weight is spread evenly, and falls towards 1 as a few cells take most of it.

  Both conditions catch the case the rule exists for: a few cells carrying most of the weight, so that a misclassified patch could drive the district's value. A low cropland share on its own does not, if the cropland is spread over many cells.

### Fallback review (December 2026)

The first rule also required cropland to cover at least 2% of the district. On the first real run, 30 of 116 districts fell back, so the rule was reviewed before any code changed, as this section required:

- **All 30 fell back on the 2% share.** Eleven of them, all in Western Province, also had fewer than 5 cells with cropland. WorldCover maps almost no cropland there (district shares of 0–0.06%), although the province grows rice, cassava, and maize. A 2024 comparison of 11 cropland maps against field reference data in 8 countries, including Zambia (*How accurate are existing land cover maps for agriculture in Sub-Saharan Africa?*, *Scientific Data*, 2024, https://doi.org/10.1038/s41597-024-03306-z), found that WorldCover had the highest average precision, which suggests it tends to under-map cropland.
- **The other 19 had 21–255 cells with cropland**, mostly in North-Western, Northern, and Luapula Provinces. Their cropland weight was spread over many cells, so the 2% limit was not protecting against the problem it was meant for.
- **Weighting matters in borderline years.** On 48 sample months (January 1991–2020, February 2006–2020, and December 2023–February 2024), cropland- and area-weighted rainfall differed by a median of 2% in the districts that use cropland weighting, with a year-to-year correlation of 0.996. But in 30 of those 86 districts, at least one of the six driest Januaries changed, and in February 2024 the gap reached 40% (Namwala).

With the rule above, **13 districts fall back**: Kalabo, Limulunga, Lukulu, Mitete, Mongu, Nalolo, Senanga, Sesheke, Shangombo, Sikongo, and Sioma (Western Province), plus Livingstone and Lunga, whose cropland weight sits in about 8 effective cells. No district that used cropland weighting before falls back now.

**Consequence.** Agricultural alerts for these 13 districts use whole-district rainfall. For Western Province this is a limit of the cropland map, not a sign that the province has no farms. If the cropland map, the boundaries, or the limits change, the number of districts falling back will differ from 13: review the list here again before changing the code. A different cropland map (for example Digital Earth Africa's) was considered and not adopted, because the same study found it marks too much land as cropland in Zambia.
- **Upstream water context:** a separate rainfall series for the upper Zambezi catchment above Lake Kariba (HydroBASINS). This series is shown as context only and is not used in district alerts.
  - **Catchment (December 2026):** HydroBASINS v1c standard, level 6, for Africa. The outlet is the main-stem basin at the Kariba dam wall: of the basins within 0.15° of the wall, the one with the largest upstream area. The catchment is that basin and every basin upstream of it, traced through `NEXT_DOWN`. The Kafue joins below Kariba, so it is outside. A catchment area outside 500,000–850,000 km² stops the run for review.
  - **Rainfall:** CHIRPS v3 monthly Final, rainy-season months from October 1990, clipped to the catchment's box on the same 0.05° grid, and averaged with area weights (cell coverage × cos latitude). It uses Final data only; there is no Preliminary update.
  - **Indicators:** the observed deficit total, P20 and P10, percentile rank, SPI-3 and deficit duration of Section 3, against 1991–2020. No dry spells or onset: they describe a place, not a basin this large.
- **Pasture and water indicators (December 2026):** the monthly indicators of Section 3 are computed a second time from the area-weighted series (`indicators_monthly_area.csv`), and give a second alert level by the same rules (Section 7). For the 13 fallback districts the two series are the same, so the levels are the same (a dbt test checks this).

## 2. Time periods

- **Data record:** CHIRPS v3 starts in 1981, so the first complete season is 1981–82.
- **Season label:** a season runs from October to April and is named by its two years (for example, 2023–24 = October 2023 to April 2024).
- **Rainy season:** October to April. Targets, alerts, and evaluation cover these months only. In May–September, most districts get close to 0 mm, so a percentile threshold has no meaning.
- **Zero thresholds:** if a district's 20th percentile for a month is 0 mm, that district-month is excluded from the target and the exclusion is logged.
- **Thresholds have two uses, with different rules:**
  - **Operational thresholds** (dashboard, current-season monitoring, and the 2023–24 replay): fixed base period **1991–2020**, the WMO standard climate normal. This period ends before every season the dashboard covers, so it uses no future data.
  - **Backtest thresholds** (model labels, features, and evaluation): recomputed for each test season from that season's training seasons only (see Section 5). The fixed 1991–2020 base period is never used in the backtest.

In Sections 3 and 6, "base period" means the operational base period for monitoring and the training seasons of the current fold for the backtest.

**Base-period membership.** A monthly window or a dekad is in the base period when the calendar year of its last month is within the base years (1991–2020 gives 30 values per window). A season is in it when both of its years are (1991–92 to 2019–20, 29 seasons); this applies to the median onset date.

## 3. Indicators

| Indicator | Definition |
| --- | --- |
| Rolling three-month total | Sum of the last three calendar months of rainfall. Computed only for windows ending in December to April (Oct–Dec to Feb–Apr), which lie fully inside the rainy season |
| Season-to-date total | Rainfall from 1 October to the end of the latest month. Used in place of the three-month total for windows ending in October and November |
| Observed deficit total | The three-month total for windows ending in December to April, and the season-to-date total for windows ending in October and November. Sections 6 and 7 use this value |
| Percentile rank | Rank of the observed deficit total among the base-period totals for the same window |
| SPI-3 | Standardized Precipitation Index over three months, fitted to the base period (cross-check for the percentile rank). Windows ending in December to April only. Zero totals are handled as set out below |
| Dekadal deficit | Dekad rainfall as a percentage of the base-period median for that dekad, when that median is at least 5 mm. Otherwise, the difference from the median in mm, flagged `low_climatology = true` |
| Onset date | First day of the first dekad on or after 1 October with at least 25 mm, followed by two dekads totalling at least 20 mm (see below) |
| Onset delay | Days between the district's base-period median onset date and this season's onset date. Before onset has occurred, the number of days elapsed since the median onset date |
| Dry spell | Longest run of consecutive **dry pentads** since this season's onset, using CHIRPS Final pentads. A pentad is dry if it has less than 5 mm. Reported in days (the sum of the pentads' lengths). Not computed before onset (see below) |
| Deficit duration | Number of consecutive months with the observed deficit total below the 20th percentile |

Monthly totals alone can hide a mid-season dry spell inside an otherwise normal month, so the dekadal and dry-spell indicators are required, not optional.

### How the indicators are calculated

All indicators use the agricultural rainfall series (Section 1). Monthly indicators are reported for each rainy-season month as known at the **end** of that month.

- **20th percentile (P20):** linear interpolation between the sorted base-period totals. This is NumPy's default and PostgreSQL's `percentile_cont`, so both give the same threshold. A total is **below P20** only if it is strictly less than P20.
- **Percentile rank:** 100 × (base totals below the value + half the base totals equal to it) ÷ number of base totals.
- **SPI-3:** the gamma distribution is fitted by maximum likelihood with its location fixed at 0. The probability is kept between 0.000001 and 0.999999, which limits SPI-3 to about ±4.75. SPI-3 is not reported when all base totals are equal or the fit fails, and each case is logged.
- **Deficit duration:** counted within a season, so it restarts each October.
- **Onset status at the end of a month:** `confirmed` (the onset dekad and both follow-up dekads are complete), `provisional` (a dekad reached 25 mm but the follow-up dekads are not complete), `not yet`, or `no onset` (no candidate up to the end of January was confirmed). Only a confirmed onset is used for the onset delay and dry spells.
- **Median onset date:** "no onset" seasons count as later than any onset. If more than half the base seasons had no onset, the district has no typical onset date and its onset delay is not reported.
- **Onset delay before onset is confirmed:** the days elapsed since the median onset date, or 0 if that date has not passed yet. It is a lower bound: the delay can only grow.
- **Dry spells:** the longest run of dry pentads between the confirmed onset date and the end of the month, plus the current run (the one still going at the end of the month). Both are in days.

### Dry spells from pentads

The dry-spell indicator uses pentads (5-day totals), not daily CHIRPS:

- The CHC describes CHIRPS daily values as derived from pentads, not as an independent daily product. Each pentad total is split across its days using ERA5 or IMERG. When that helper dataset shows no rain but CHIRPS does, the total is spread evenly over the days, which can create runs of wet days that are an artefact of the method. Those artefacts would shorten dry spells. The CHC recommends pentadal or monthly totals wherever the analysis allows.
- **Dry pentad:** less than 5 mm, which is an average of 1 mm a day, the same threshold as the usual daily definition.
- **Pentad lengths:** pentads 1 to 5 of each month are 5 days each (days 1–5, 6–10, 11–15, 16–20, 21–25). Pentad 6 runs from day 26 to the end of the month, so it is 3 to 6 days. A spell's length in days is the sum of its pentads' lengths.
- **Start of counting:** onset always starts on the first day of a dekad (Section 3), and each dekad is exactly two pentads, so counting starts on a pentad boundary.
- **Data needed:** pentads are only used from October to April, so only those months are downloaded.

**Limitation.** Dry spells are measured in steps of about 5 days. A pentad with one rainy day of 5 mm or more and four dry days counts as wet, so pentad-based spells can be shorter than the true run of dry days. The indicator is therefore conservative: it can miss a spell, but it does not invent one.

### Early season (October and November)

A three-month window ending in October (Aug–Oct) or November (Sep–Nov) includes dry-season months with close to 0 mm. Percentile ranks and SPI fits on those windows are unstable, so they are not computed. The season-to-date total takes their place until December, when the first full rainy-season window (Oct–Dec) is available.

### Season onset

The onset rule follows the AGRHYMET (1996) definition as applied to Zambia by Hachigonta, Reason and Tadross (2008), *An analysis of onset date and rainy season duration over Zambia*, Theoretical and Applied Climatology 91: 229–243:

- search from 1 October, dekad by dekad
- onset is the first day of the first dekad with **at least 25 mm**, if the next **two dekads total at least 20 mm**
- if no onset is found by 31 January, record "no onset" for that season and log it

The rule is applied to the agricultural district series: cropland-weighted, or area-weighted where the cropland fallback applies (Section 1). The 31 January cut-off is a working value. The rule needs rainfall from the two dekads after a candidate onset, so the onset is confirmed about 20 days after it happens. Until then, the dashboard shows it as "provisional", and the backtest uses only the onset known on the alert date.

### Zero totals and small medians

- **SPI-3:** fit a gamma distribution to the non-zero totals in the base period, and combine it with the share of zero totals *q*: *H(x) = q + (1 − q) G(x)*. If more than 20% of the base-period totals for a window are zero, do not report SPI-3 for that district and window, and log it.
- **Dekadal deficit:** a percentage of a median close to 0 mm is meaningless, so the 5 mm limit in the table switches to an absolute difference in mm.

The 5 mm and 20% limits are working values. Once the indicators are computed, record how many district-windows hit each limit, and review the limits here if many do.

**Limit check (December 2026, 1991–2020 base, data to October 2026).**

| Limit | Count | Assessment |
| --- | --- | --- |
| District-months with a zero P20 threshold | 0 | No exclusions needed |
| District-windows without SPI-3 (more than 20% zeros, or no fit) | 0 | Limit not reached |
| District-dekads with a median below 5 mm | 426 of 2,436 (17%) | All in the first and last dekads of the season: 1–31 October (248), 1–30 April (176), and 1–10 November (2). These are the dry edges of the season, where a percentage of a few millimetres would be misleading, so the mm difference is the right measure. No change. |
| District-seasons with no onset | 0 of 5,220 completed (1981–82 to 2025–26) | Every season had an onset by the end of January |

These counts are written to `data/processed/indicator_limits.csv` each time the indicators are computed.

## 4. Alert date and data versions

CHIRPS v3 comes in two versions:
- **Preliminary:** published two days after each pentad (the 2nd, 7th, 12th, 17th, 22nd, and 27th of each month).
- **Final:** published around the third week of the following month.

**Alert rule:** an alert for target month *T* is issued on the 3rd day of *T*, using:

- CHIRPS **Final** data up to and including month *T−2*
- CHIRPS **Preliminary** pentads for month *T−1*

The backtest must follow the same rule. Check whether archived Preliminary files exist for the test seasons. As checked in December 2026, the CHIRPS v3 Preliminary archive for Africa starts in January 2025 (pentads; only a few dekads are kept), so only the 2025–26 season has Preliminary data for every alert date. If they do not, use Final data for *T−1* as a stand-in and label every result from that backtest as an **optimistic upper bound**.

The dashboard shows the data version (Preliminary or Final) and the observation date for every value.

**Current-season monitoring (December 2026).** The monitoring tables follow the same rule. They use Final data wherever it exists, and fill the months after it from Preliminary pentads (`src/zdw/current.py`):

- a Preliminary dekad is the sum of its two pentads, and a Preliminary month the sum of its six; a month gets a value only when all six pentads are in, so a month in progress never enters the alerts
- a Final file always replaces the Preliminary one for the same period
- an indicator row is labelled `preliminary` if any rainfall behind it is Preliminary: a month in its observed window, or a dekad or pentad from 1 October to the end of the month (onset and dry spells)

Summing pentads gives the same district total as a monthly file only to within rounding, because CHIRPS makes each product separately; the Final release replaces these values anyway. The backtest and the 2023–24 replay read Final data only.

## 5. Model

- **Target:** rainfall in month *T* is below the district's own 20th percentile for that calendar month. Rainy-season months only.
- **Thresholds:** calculated from **training seasons only**. Test-season rainfall must never affect a threshold used to label or predict.
- **Features (core model):** rainfall only, all available on the alert date. These include recent monthly totals, the observed deficit total and its percentile rank, SPI-3, dekadal deficits, onset delay, dry-spell length, deficit duration, calendar month, and district climatology. Where an indicator is not defined (for example, SPI-3 in October and November, or dry spell before onset), the model receives it as missing with an indicator flag, not as zero.
- **Feature details:** for target *T*, the features come from the end of *T−1*: rainfall in *T−1*, *T−2*, and *T−3*; *T−1* rainfall as a percentage of its training-season mean; the observed deficit total, its percentile rank, SPI-3, the below-P20 flag, and the deficit duration; the three dekadal deficits of *T−1* (mm from the median); onset confirmed, onset delay, the longest and current dry spells; the target month; and the target month's training-season mean, P20, and climatological probability. October targets have no *T−1* indicators (September is outside the rainy season), so those features are missing and flagged.
- **Classifier:** scikit-learn's `HistGradientBoostingClassifier` (learning rate 0.05, 300 iterations, at most 15 leaves, at least 40 rows per leaf, L2 regularisation 1.0, fixed random seed). It handles missing values directly; the missing-value flags are passed as well.
- **Optional extension:** add the Niño 3.4 index. Report it as a separate model, so the rainfall-only result stays visible.
  - **Source:** NOAA CPC monthly Niño 3.4 sea surface temperature (ERSSTv6), `detrend.nino34.ascii.txt`, TOTAL column. The file's ready-made anomalies use base periods centred on each year, which include later years, so they are not used.
  - **Timing:** CPC publishes a month's value early in the following month, so on the 3rd of *T* the value for *T−1* may not be out yet. Only months *T−2* and earlier are used.
  - **Anomalies:** computed in each fold against the mean for each calendar month over the 30 seasons (October–September) before the test season.
  - **Features:** the anomaly in *T−2*, the mean anomaly over *T−4* to *T−2*, and the change from *T−4* to *T−2*.
  - **Variants:** ENSO affects southern and northern Zambia differently, so the ENSO model also gets each district's location (area-weighted centre). A "location" variant without ENSO is run as well, so that the difference between the two isolates what ENSO adds. Differences are tested with a paired season bootstrap.
  - **Result (December 2026):** Niño 3.4 lowered the Brier skill score by 0.083 (95% CI −0.139 to −0.029). See `docs/results/stage3b_enso.md`.
- **Split:** expanding window by season, never at random.
  - Minimum training period: 20 seasons (1981–82 to 2000–01).
  - Test seasons: **2001–02 to 2025–26** (25 seasons), evaluated one at a time.
  - For test season *S*: compute percentiles, SPI-3 fits, and labels from the seasons before *S* only; train on those seasons; predict *S*; then add *S* to the training set for the next fold.
  - 2023–24 is a test season like any other, so its result is fully out-of-sample (trained on 1981–82 to 2022–23). It is also reported separately as the case study.
  - Early folds have short training records (with 20 seasons, the 20th percentile is about the 4th-driest value), so report results for the early folds (2001–02 to 2005–06) separately as a sensitivity check.

## 6. Baseline and evaluation

- **Persistence baseline (yes/no):** flag month *T* if month *T−1* (Preliminary) was below its own 20th percentile. If *T−1* has no valid threshold (it is outside the rainy season, or excluded by the zero-threshold rule), the baseline makes no flag. This always applies to October targets, because September is outside the rainy season. Report every metric both with and without October targets.
- **Climatology baseline (probability):** for each district and target month, the forecast probability is the share of training seasons in which that month fell below the 20th percentile, about 0.2 by construction. It shows whether the model adds anything beyond the long-term average.
- **From probability to flag:** the model outputs a probability, and a month is flagged when the probability is at or above a cut-off. The cut-off is chosen inside each fold, using training seasons only:
  1. hold out the last 5 training seasons as a validation set
  2. fit the model on the earlier training seasons
  3. choose the cut-off that maximises F1 on the validation set
  4. refit the model on all training seasons and apply that cut-off to the test season

  Record the cut-off for every fold. Test-season data must never affect the cut-off. The cut-off is searched in steps of 0.01; ties go to the higher cut-off (fewer false alerts). The validation rows use the fold's thresholds, which include the validation seasons. That is training data only, so the test season is still untouched.
- **Metrics:**
  - for yes/no flags (model and persistence): precision, recall, F1, missed events, and false alerts
  - for probabilities (model and climatology): Brier score, **Brier skill score** against climatology (*BSS = 1 − BS_model / BS_climatology*), area under the precision–recall curve, and a reliability diagram

  Accuracy is not reported, because about 80% of months are negative by construction.
- **What "beats the baseline" means:** the model must have a higher F1 than persistence **and** a Brier skill score above 0, with the 95% confidence intervals below supporting both.
- **The "always flag" floor:** with about 22% of months below P20, flagging every month scores an F1 of about 0.36, higher than persistence. A model can therefore "beat" persistence on F1 by flagging almost everything. Always report the always-flag F1 and the share of months the model flagged; a flag whose F1 interval does not clear the always-flag F1 is no better than flagging everything.
- **Uncertainty:** 95% confidence intervals from a bootstrap that resamples **whole seasons** (the 25 test seasons in Section 5). Neighbouring districts and dry years are strongly correlated, so resampling district-months would overstate confidence.
- **Reporting:** if the model does not beat the persistence baseline, report that clearly.

### Stage 3c plan: a simple ENSO-informed model (fixed December 2026, before any code or results)

This plan is written before Stage 3c is built or run, so the results cannot shape it. Stage 3 found no skill in the rainfall-only model, and Stage 3b found that adding Niño 3.4 to every month and district made it worse. Stage 3c tests one narrower idea: that ENSO's signal is real but limited to the peak of the season and the south-west, and was diluted by fitting it everywhere in a 21-feature model.

**Questions.**

- **H1:** does an ENSO-informed logistic regression have a Brier skill score above 0 against climatology for December–March targets?
- **H2:** is that model better than the same model without ENSO on those targets? The difference isolates what ENSO adds.

**Target, folds and data rules.** Unchanged from Sections 4–6: month *T* below the district's training-season P20; the 25 expanding-window test seasons (2001–02 to 2025–26); thresholds from training seasons only; Preliminary pentads for *T−1* where archived and Final data as a stand-in elsewhere (an optimistic upper bound); Niño 3.4 from *T−2* and earlier only, with anomalies against the 30 seasons before the test season.

**Region, fixed in advance.** "South-west" means Southern, Western, Lusaka and Central Provinces (48 districts). These are the provinces furthest south, and the 2023–24 El Niño drought hit them hardest. No other split will be tried.

**Models (exactly two).** Both are logistic regressions (scikit-learn `LogisticRegression`, L2 penalty, C = 1.0, lbfgs solver, no class weights so the probabilities stay calibrated). Features are standardised using the training rows of each fold. No setting is tuned. Both are fitted on all rainy-season targets (October to April) of the training seasons.

| Model | Features |
| --- | --- |
| **3c-A: rainfall** | logit of the climatological probability; the percentile rank of the observed deficit total at the end of *T−1* (missing in October, filled with 50 and flagged); the below-P20 flag; *T−1* rainfall as a percentage of its training mean (capped at 300%); target-month indicators; the south-west indicator |
| **3c-B: rainfall + ENSO** | everything in 3c-A, plus the mean Niño 3.4 anomaly over *T−4* to *T−2*; that anomaly × the south-west indicator; that anomaly × a December–March target indicator |

**Primary test.** On December–March targets (11,600 district-months over the 25 test seasons):

- H1 holds if the lower end of the 95% season-bootstrap interval of 3c-B's Brier skill score is above 0.
- H2 holds if the lower end of the 95% paired season-bootstrap interval of the Brier score difference (3c-A minus 3c-B) is above 0.

**Decision.**

- **H1 and H2 both hold:** ENSO adds real skill in the peak season. The dashboard's model-risk label can then say so for December–March. Alert levels stay observed-only until a separate review (Section 7).
- **H2 only:** ENSO carries a signal, but not enough to beat climatology. Move to seasonal forecast hindcasts (a Stage 3d plan).
- **Neither:** drop ENSO-only models. Stage 3d decides whether hindcasts are worth the work.

**Secondary results (reported, not used for the decision).** ROC AUC and reliability; the south-west December–March subset; all targets; the 2023–24 fold; rows with Preliminary data only. Flags use a fixed cut-off of 0.30, about 1.5 times the climatological rate, in place of the F1 rule. That rule flagged 95% of months in Stage 3. Missed events, false alerts and F1 are reported against persistence and the always-flag floor, at that cut-off.

**What will not be done.** No other features, regions, months, models or settings will be tried and reported as Stage 3c. Any new idea that comes from the results goes into a new written plan first. Every result above is reported whatever it shows, in `docs/results/stage3c_enso_logistic.md`.

**Limits.** There are only 25 test seasons, and few of them had a strong El Niño or La Niña in December–March (the count will be reported). The intervals may be wide. A null result can mean too few seasons, not no effect.

**Result (December 2026).** Neither test passed. On December–March targets, 3c-B's Brier skill score was 0.007 (95% CI −0.021 to 0.038), and adding ENSO changed it by 0.0015 (−0.024 to 0.029). As the plan decides, ENSO-only models are dropped. See `docs/results/stage3c_enso_logistic.md`.

## 7. Alert levels (proposed)

The levels use observed rainfall only. The backtest (Stage 3) and the Niño 3.4 extension (Stage 3b) found no skill in the one-month-ahead model flag: it was on in about 95% of district-months, and adding Niño 3.4 made it worse. So the model no longer sets any level. Its risk and the Niño 3.4 anomaly are shown beside the levels as context.

| Level | Closest National Drought Plan stage | Rule | Field checks |
| --- | --- | --- | --- |
| Watch | Pre-alert | Three-month total below the 20th percentile (about SPI −0.84) | Review crop-condition reports and confirm with district agriculture officers; share the alert with the District Disaster Management Committee; start watching water points and livestock prices |
| Warning | Alert | Any one of: three-month total below the 10th percentile (about SPI −1.28); two or more consecutive months below the 20th percentile; a dry spell of 20+ days (four or more consecutive dry pentads) in Dec–Feb | Field crop and pasture checks; fodder stock checks and start sourcing feed; check water points are working and record levels; check livestock prices against normal for the season |
| Alert | Between alert and emergency | Two or more of the Warning conditions at the same time | Prioritised visits from the ranked list; escalate to the District Disaster Management Committee and DMMU with evidence of impacts; prepare water-system repairs and small-scale feed provision |

The levels are nested: a district at Warning or Alert also counts as having reached Watch. Alert asks for two independent signs of drought (for example, a deep deficit and a long dry spell), in place of the model flag it replaced.

**ENSO context.** Each alert shows the Niño 3.4 sea-surface temperature anomaly for month *T−2* (the latest month known on the alert date), against a 1991–2020 base, with a phase label: El Niño at +0.5 °C or more, La Niña at −0.5 °C or less, otherwise neutral. This is a single-month indication, not NOAA's official Oceanic Niño Index. It is shown as seasonal context and never changes the level.

In this table, "three-month total" means the observed deficit total from Section 3: the season-to-date total for windows ending in October and November. The dry-spell limit is 20 days because spells are measured in whole pentads (Section 3); four standard pentads make 20 days, which is the closest match to the earlier 21-day rule.

**Sources (reviewed December 2026, `docs/alert_levels_review.md`).** Zambia's National Drought Plan (2018) sets the stage structure (normal, pre-alert, alert, emergency) and the roles (ZMD monitors; the Ministry of Agriculture's Early Warning Unit; district committees as the clearing house for early warning; DMMU coordinates), but gives no rainfall thresholds or field checks. The thresholds match common SPI practice: P20 is near the start of the US Drought Monitor's moderate drought (SPI −0.8) and P10 near severe drought (−1.3); WMO's SPI guide treats −1.0 and below as drought. The livestock, feed and water checks follow the LEGS Drought Tool (2018) Alert and Alarm stages. An NDP emergency needs evidence of impacts, so the project's Alert leads to escalation with field evidence, never to an emergency on rainfall alone. Open points: the 20-day dry-spell length (to check with ZMD), and the National Anticipatory Action Framework 2026–2030 (launched November 2026).

### Levels and checks by sector (December 2026)

Each district gets two levels on each alert date, by the same rules:

- **Crops:** from the agricultural series (cropland-weighted, or area-weighted for the 13 fallback districts). This is the level used everywhere else, including the validation (Section 8).
- **Pasture and water:** from whole-district rainfall (Section 1).

The field checks are split by sector, and each follows its own level: crop checks follow the crop level, and pasture and water checks follow the pasture-and-water level. The split uses the same reviewed checks as the table above, with nothing added (`dbt/seeds/alert_level_checks.csv`, columns `crop_checks`, `pasture_checks` and `water_checks`).

The follow-up ranking (Section 9) orders districts by the higher of the two levels first, then by the crop level, then as before. In the first run (data to October 2026), the two levels agreed in 94.6% of district-months. Where they differ, it matters for which checks come first: in February 2024, for example, Kalomo and Manyinga were at Warning for crops but at Alert for pasture and water.

### Labelling observed and predicted values

The alert levels combine two measures that answer different questions:

| Measure | Question | Window | Status |
| --- | --- | --- | --- |
| Observed deficit | Has it already been unusually dry? | Three-month total ending in month *T−1* (season-to-date total when *T−1* is October or November) | Observed (Final or Preliminary) |
| Predicted risk (context only) | Will next month be unusually dry? | Single month *T* | Forecast; no skill in the backtest, so it does not set a level |

The dashboard must:

- show the two measures in separate fields, never as one combined score
- name the window in every label (for example, "Observed: 3-month total, Nov–Jan" and "Forecast: February rainfall")
- use a different visual style for forecasts (for example, hatched fill or an outline) from observed values
- for every Watch, Warning, or Alert, list which observed conditions triggered it (observed deficit below P20 or P10, deficit duration, dry spell)
- label the model risk and the ENSO phase as context that does not set the level
- include a tooltip definition of each measure and its data version (Preliminary or Final)

## 8. Impact reports

- **Collection:** two saved ReliefWeb searches (below) define which reports are considered. They are run through the ReliefWeb API with the project's approved `appname` (`python -m zdw.reliefweb search`), or by hand in a browser. ReliefWeb's robots rules disallow automated access to RSS feeds, search pages and paging through results, so nothing scrapes those pages. Reports are listed in `data/reference/impact_reports.csv`, and only listed reports are fetched (`python -m zdw.reliefweb fetch`). Other sources (for example IFRC GO appeal documents) are added to the same list. Scrape other sources only where robots.txt and the site terms allow it.
- **Two lists:** `impact` (what happened in Zambia, October 2023 to June 2024, searched with Zambia as the primary country) and `early_warning` (warnings up to the 29 February 2024 declaration, searched with Zambia as any country, because most were regional).
- **Stored fields:** title, source organisation, the date printed on the document, ReliefWeb's original publication and posting dates, and URL. Relevant text is kept on the local computer only, not in Git. ReliefWeb's terms allow copying for personal, non-commercial use but not redistributing or compiling the material.
- **Hand-coded fields:**
  - impact type (crops, livestock, pasture, water, food security)
  - geographic level (regional, national, province, district)
  - provinces and districts named
  - period covered
  - whether the reported date is an onset date or a publication date
  - short key facts, in the coder's own words
- **Codebook and checks:** `docs/report_coding.md` defines every column and its allowed values. `python -m zdw.reports check` enforces them.
- **Weak validation label:** the official list of drought-declared districts. Published counts differ between sources (for example, 84 of 116, 84 of 117, and 89). **List used:** the 84 of 116 districts shown as affected on the "People in need of humanitarian support" map in the DMMU Food Security Drought Response Plan (April 2024, page 3; report R002), read from the map's vector colours and stored in `data/reference/declared_districts_2024.csv`. It is used because it is the government's own list, it matches the 84 of 116 quoted by most reports, and its 84 districts lie in the 8 provinces the government named. `python -m zdw.validation` scores each alert level against it (hits, misses, false alerts, probability of detection, false alarm ratio), at the declaration and at the end of the season.

- **Impacts by sector (`python -m zdw.impacts`):** for each checked impact report and each sector it reports (crops, food security, livestock, pasture, water), the deficit in the report's own area (districts named; otherwise the provinces named; otherwise all districts) is compared with the report's publication date. Crop and food-security reports use the cropland-weighted series, livestock, pasture and water the whole-district series (Section 7), and water reports also the Upper Zambezi catchment above Kariba (Section 1). The same run gives, per district and province, the first month below P20 and P10 and how long the deficit lasted. Results: `docs/results/stage5b_impacts.md`.

## 9. Lead-time measurement (2023–24 replay)

For each district and alert level:

**lead time = date of the first published report naming that district (or its province) − date of the first alert**

Report the result in weeks. Also report the lead time relative to the national drought emergency declared on 29 February 2024 (FAO Zambia case study). This turns "earlier alerts could improve preparedness" into something measurable.

**How the replay is built.** Alerts are issued monthly, on the 3rd of each target month from October 2023 to April 2024. The observed conditions (observed deficit below P20 or P10, deficit duration, December–February dry spell) come from the operational indicators (1991–2020 base, Section 2) at the end of the previous month. The levels follow Section 7 and use these observed conditions only. The model risk from the 2023–24 backtest fold (trained only on 1981–82 to 2022–23) and the Niño 3.4 anomaly are kept beside them as context.

`python -m zdw.timeline` measures the lead times against the coded reports, using two report dates: the date the codebook rule gives (the reported onset where a report states one, otherwise the publication date) and the publication date, when the information became available. Reports marked `Claude (draft)` are left out until a person has checked them.

### Follow-up ranking

For every alert date, districts are ranked for field follow-up by: the higher of the crop and the pasture-and-water level (Section 7); then the crop level; then the number of Warning conditions met; then the driest observed deficit (lowest percentile rank); then the longest deficit duration and dry spell. Each row carries the field checks proposed for its level (Section 7) and whether the level escalated, eased or stayed the same since the previous month. The ranking is the dbt mart `fct_followup_ranking`.

## 10. Data warehouse and dashboard

PostgreSQL holds the raw tables that the Python pipeline loads (schema `zdw`). A dbt project (`dbt/`) builds three layers on top of them:

- **Staging** (`zdw_staging`): one view per loaded table, with consistent names and types.
- **Intermediate** (`zdw_intermediate`): Niño 3.4 anomalies against 1991–2020, and the Section 7 alert level for every district and target month of every season.
- **Marts** (`zdw_marts`): dashboard-ready tables.

dbt tests check keys, allowed values and relationships. They also check that the SQL alert levels equal the Python replay for 2023–24, and that the first alert dates equal those used for the report lead times. So the dashboard and the written results cannot disagree. Tableau Public cannot connect to PostgreSQL, so the marts are exported to CSV with the district boundaries as GeoJSON (`docs/dashboard.md`).

## 11. Reference systems

Compare the 2023–24 alert timeline with the Zambia Drought Management System (ZADMS) where its outputs are accessible, and note agreements and differences.
