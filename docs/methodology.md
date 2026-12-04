# Methodology decisions

This file records the rules the pipeline must follow, so results can be reproduced and reviewed. Change a rule here before changing it in code.

## 1. Spatial units

- **District boundaries:** geoBoundaries Zambia ADM2 (gbOpen, 2020). This dataset has 116 districts (checked against the geoBoundaries API, November 2026). Do not mix boundary editions or sources.
- **Provinces:** geoBoundaries district files do not usually include a province field. Assign each district to a province from geoBoundaries ADM1, either with a spatial join (district centroid within province) or a lookup table. Then check that the result has 10 provinces and 116 districts.
- **Name crosswalk:** a table (planned at `data/reference/district_name_crosswalk.csv`) will map each boundary name to the spellings found in reports (for example, variants of Shang'ombo and Chienge). Every coded report links to districts through this table.
- **Aggregation:** for each district, calculate two rainfall values:
  - an **area-weighted** mean over the whole district
  - a **cropland-weighted** mean, using the ESA WorldCover 2021 (v200) cropland class (class 40)

  Use the cropland-weighted value for agricultural alerts. Keep the area-weighted value for water and pasture context.
- **Cropland weights:** for each CHIRPS cell (0.05°), the weight is the fraction of its 10 m WorldCover pixels classed as cropland, multiplied by the fraction of the cell inside the district.
- **Fallback rule:** use the area-weighted value instead, and set `cropland_fallback = true`, if either condition holds:
  - cropland covers less than **2%** of the district's area, or
  - fewer than **5** CHIRPS cells in the district have a cropland fraction of at least 1%.

  Below these limits, a few cells would carry most of the weight, so a misclassified patch could drive the district's value. The limits are working values: after the cropland shares are computed, record how many districts fall back and which ones. If more than about 10 districts fall back, or a known farming district does, review the limits here before changing the code.
- **Upstream water context:** a separate rainfall series for the upper Zambezi catchment above Lake Kariba (HydroBASINS). This series is shown as context only and is not used in district alerts.

## 2. Time periods

- **Data record:** CHIRPS v3 starts in 1981, so the first complete season is 1981–82.
- **Season label:** a season runs from October to April and is named by its two years (for example, 2023–24 = October 2023 to April 2024).
- **Rainy season:** October to April. Targets, alerts, and evaluation cover these months only. In May–September, most districts get close to 0 mm, so a percentile threshold has no meaning.
- **Zero thresholds:** if a district's 20th percentile for a month is 0 mm, that district-month is excluded from the target and the exclusion is logged.
- **Thresholds have two uses, with different rules:**
  - **Operational thresholds** (dashboard, current-season monitoring, and the 2023–24 replay): fixed base period **1991–2020**, the WMO standard climate normal. This period ends before every season the dashboard covers, so it uses no future data.
  - **Backtest thresholds** (model labels, features, and evaluation): recomputed for each test season from that season's training seasons only (see Section 5). The fixed 1991–2020 base period is never used in the backtest.

In Sections 3 and 6, "base period" means the operational base period for monitoring and the training seasons of the current fold for the backtest.

## 3. Indicators

| Indicator | Definition |
| --- | --- |
| Rolling three-month total | Sum of the last three calendar months of rainfall |
| Percentile rank | Rank of the three-month total among the base-period totals ending in the same month |
| SPI-3 | Standardized Precipitation Index over three months, fitted to the base period (cross-check for the percentile rank) |
| Dekadal deficit | Dekad rainfall as a percentage of the base-period median for that dekad |
| Dry spell | Longest run of consecutive days below 1 mm since season onset (daily CHIRPS) |
| Deficit duration | Number of consecutive months with the three-month total below the 20th percentile |

Monthly totals alone can hide a mid-season dry spell inside an otherwise normal month, so the dekadal and dry-spell indicators are required, not optional.

## 4. Alert date and data versions

CHIRPS v3 comes in two versions:
- **Preliminary:** published two days after each pentad (the 2nd, 7th, 12th, 17th, 22nd, and 27th of each month).
- **Final:** published around the third week of the following month.

**Alert rule:** an alert for target month *T* is issued on the 3rd day of *T*, using:

- CHIRPS **Final** data up to and including month *T−2*
- CHIRPS **Preliminary** pentads for month *T−1*

The backtest must follow the same rule. Check whether archived Preliminary files exist for the test seasons. If they do not, use Final data for *T−1* as a stand-in and label every result from that backtest as an **optimistic upper bound**.

The dashboard shows the data version (Preliminary or Final) and the observation date for every value.

## 5. Model

- **Target:** rainfall in month *T* is below the district's own 20th percentile for that calendar month. Rainy-season months only.
- **Thresholds:** calculated from **training seasons only**. Test-season rainfall must never affect a threshold used to label or predict.
- **Features (core model):** rainfall only, all available on the alert date. These include recent monthly totals, percentile ranks, SPI-3, dekadal deficits, dry-spell length, deficit duration, calendar month, and district climatology.
- **Optional extension:** add the Niño 3.4 index. Report it as a separate model, so the rainfall-only result stays visible.
- **Split:** expanding window by season, never at random.
  - Minimum training period: 20 seasons (1981–82 to 2000–01).
  - Test seasons: **2001–02 to 2025–26** (25 seasons), evaluated one at a time.
  - For test season *S*: compute percentiles, SPI-3 fits, and labels from the seasons before *S* only; train on those seasons; predict *S*; then add *S* to the training set for the next fold.
  - 2023–24 is a test season like any other, so its result is fully out-of-sample (trained on 1981–82 to 2022–23). It is also reported separately as the case study.
  - Early folds have short training records (with 20 seasons, the 20th percentile is about the 4th-driest value), so report results for the early folds (2001–02 to 2005–06) separately as a sensitivity check.

## 6. Baseline and evaluation

- **Persistence baseline:** flag month *T* if month *T−1* (Preliminary) was below its own 20th percentile.
- **Metrics:** precision, recall, F1, Brier score, missed events, and false alerts. Accuracy is not reported, because about 80% of months are negative by construction.
- **Uncertainty:** 95% confidence intervals from a bootstrap that resamples **whole seasons** (the 25 test seasons in Section 5). Neighbouring districts and dry years are strongly correlated, so resampling district-months would overstate confidence.
- **Reporting:** if the model does not beat the persistence baseline, report that clearly.

## 7. Alert levels (proposed)

| Level | Rule | Proposed field checks |
| --- | --- | --- |
| Watch | Three-month total below the 20th percentile, **or** model risk flag on | Review crop-condition reports; confirm with district agriculture officers |
| Warning | Three-month total below the 10th percentile, **or** two or more consecutive months below the 20th percentile, **or** a dry spell of 21+ days in Dec–Feb | Field crop and pasture checks; fodder stock checks; water-point level readings |
| Alert | Warning conditions **and** a model risk flag for the coming month | Prioritised visits from the ranked list; escalation to district disaster committees |

The thresholds and checks are working proposals. Before the dashboard is finalised, check them against Zambia's National Drought Plan (2018) and FAO drought guidance, and cite the source for each check.

### Labelling observed and predicted values

The alert levels combine two measures that answer different questions:

| Measure | Question | Window | Status |
| --- | --- | --- | --- |
| Observed deficit | Has it already been unusually dry? | Three-month total ending in month *T−1* | Observed (Final or Preliminary) |
| Predicted risk | Will next month be unusually dry? | Single month *T* | Forecast |

The dashboard must:

- show the two measures in separate fields, never as one combined score
- name the window in every label (for example, "Observed: 3-month total, Nov–Jan" and "Forecast: February rainfall")
- use a different visual style for forecasts (for example, hatched fill or an outline) from observed values
- for every Watch, Warning, or Alert, list which condition triggered it (observed deficit, dry spell, deficit duration, or model flag), because a Watch from an observed deficit and a Watch from a forecast call for different checks
- include a tooltip definition of each measure and its data version (Preliminary or Final)

## 8. Impact reports

- **Collection:** use the ReliefWeb API (an approved `appname` is required; request it early). Scrape other sources only where robots.txt and the site terms allow it.
- **Stored fields:** title, source organisation, publication date, URL, and relevant text.
- **Hand-coded fields:**
  - impact type (crops, livestock, pasture, water, food security)
  - geographic level (national, province, district)
  - districts named
  - period covered
  - whether the reported date is an onset date or a publication date
- **Weak validation label:** the official list of drought-declared districts. Published counts differ between sources (for example, 84 and 89 of 116 districts). Record which list is used and why.

## 9. Lead-time measurement (2023–24 replay)

For each district and alert level:

**lead time = date of the first published report naming that district (or its province) − date of the first alert**

Report the result in weeks. Also report the lead time relative to the national drought emergency declared on 29 February 2024 (FAO Zambia case study). This turns "earlier alerts could improve preparedness" into something measurable.

## 10. Reference systems

Compare the 2023–24 alert timeline with the Zambia Drought Management System (ZADMS) where its outputs are accessible, and note agreements and differences.
