# Alert levels and field checks: review against national and international guidance

Reviewed December 2026 (audit item #3; methodology Section 7). This note compares the Watch / Warning / Alert rules and their field checks with:

- **NDP 2018:** Government of Zambia, *National Drought Plan* (2018), as published on the UNCCD country profile page: https://www.unccd.int/sites/default/files/country_profile_documents/1%2520FINAL_NDP_Zambia.pdf
- **WMO 2012:** World Meteorological Organization, *Standardized Precipitation Index User Guide* (WMO-No. 1090), by M. Svoboda, M. Hayes and D. Wood.
- **USDM:** the SPI ranges used for the US Drought Monitor drought categories, as published on drought.gov.
- **LEGS 2018:** *LEGS Drought Tool*, Livestock Emergency Guidelines and Standards, March 2018: https://www.livestock-emergency.net/wp-content/uploads/2023/10/LEGS-Drought-Tool_May-2018.pdf
- **FAO:** the FAO Drought Portal (integrated drought management) and FAO anticipatory-action practice for drought.

## 1. What the National Drought Plan sets out

- **Stages:** the NDP uses four drought stages: normal, pre-alert, alert and emergency (Section 6.4.1 and Annex 1).
  - **Pre-alert:** declared when monitoring shows the initial state of a drought.
  - **Alert:** declared when there is a significant probability (more than 30%) of forthcoming water deficits.
  - **Emergency:** declared when drought impacts have occurred and water supply is not guaranteed if the event persists.
- **No rainfall thresholds:** the stage triggers are framed as water-supply deficit risks. The NDP gives no rainfall percentile, SPI or dry-spell threshold. It calls for a fuller set of drought indicators and an early warning system as future work.
- **Roles:**
  - ZMD (and WARMA) monitor drought.
  - DMMU coordinates the response and assesses impacts, through ZVAC.
  - The Ministry of Agriculture hosts the Early Warning Unit.
  - District Disaster Management Committees coordinate district activities and act as the clearing house for early-warning information.
- **Response actions:** the NDP's actions are institutional (contingency plans at district, provincial and national level; relief supplies; a drought task force). They are not field checks tied to a stage. Crops, livestock and water appear only as general food-security support.

**Consequence:** the NDP cannot be cited for the project's thresholds. It is the source for the stage structure, for who receives each alert, and for the escalation route (district committees, then DMMU).

## 2. Thresholds

| Project rule | Equivalent SPI (normal approximation) | Guidance | Assessment |
| --- | --- | --- | --- |
| Watch: 3-month total below P20 | about −0.84 | WMO 2012 treats SPI below −1.0 as drought (P16). USDM puts SPI −0.8 to −1.2 in "moderate drought" (D1). | Slightly more sensitive than WMO's −1.0 and at the start of USDM D1. Suitable for an early, low-cost level. |
| Warning: below P10 | about −1.28 | USDM "severe drought" (D2) is about −1.3 to −1.5. WMO's "severely dry" starts at −1.5 (P7). | Close to the start of USDM D2. Consistent with a second, more demanding level. |
| Warning: two or more consecutive months below P20 | n/a | NDP: drought is rainfall consistently short of the expected amount (Section 5.4). WMO 2012: drought events are defined by their duration below a threshold. | Consistent: persistence is a standard part of drought definitions. |
| Warning: Dec–Feb dry spell of 20+ days | n/a | No national threshold found. The 2023–24 reports describe the damaging event as a dry spell of more than 30 days in late January and February (SADC/FEWS NET Agromet Update Issue 04). | A working threshold: lower than the 2023–24 event, so it warns before damage peaks. Should be checked with ZMD's own dry-spell definition. |
| Alert: two or more Warning conditions | n/a | No guidance sets this combination. | Project choice, adopted after the model flag showed no skill (Stage 3). The 2023–24 replay supports it: Alerts issued by the declaration were wrong in only 1 of 19 districts (docs/results/stage5_validation.md). |

The thresholds are percentiles of each district's own 1991–2020 record, so they adapt to local climate, as the SPI does.

## 3. Field checks

| Level | Closest NDP stage | Checks before review | Checks after review | Sources |
| --- | --- | --- | --- | --- |
| Watch | Pre-alert ("initial state of a drought") | Review crop-condition reports; confirm with district agriculture officers | Review crop-condition reports and confirm with district agriculture officers (Ministry of Agriculture Early Warning Unit); share the alert with the District Disaster Management Committee; start watching water points and livestock prices | NDP 2018 (roles of MoA EWU and DDMCs); LEGS 2018 Alert stage (map and monitor water points; price falls trigger destocking support) |
| Warning | Alert (significant probability of water deficits) | Field crop and pasture checks; fodder stock checks; water-point level readings | Field crop and pasture checks; fodder stock checks and start sourcing feed; check that water points are working and record levels; check livestock prices against normal for the season | LEGS 2018 Alert stage (start sourcing feed; map and monitor water point functionality; commercial destocking when prices fall 25% or more below normal) |
| Alert | Between alert and emergency: the NDP's emergency needs impacts to have occurred, which rainfall cannot show | Prioritised visits from the ranked list; escalation to district disaster committees | Prioritised visits from the ranked list; escalation to the District Disaster Management Committee and DMMU, with evidence of impacts for a possible emergency declaration; prepare water-system repairs and small-scale feed provision | NDP 2018 (DDMCs, DMMU, emergency requires impacts; contingency plans); LEGS 2018 Alarm stage (feed at modest scale; repair water systems) |

The alert levels describe rainfall only. An NDP **emergency** stage needs evidence of impacts (crop failure, water supply, livestock losses), which the field checks collect. The project never declares an emergency on its own.

## 4. Open points

- **National Anticipatory Action Framework 2026–2030:** launched by the Government on 27 November 2026, with standard operating procedures. Its drought triggers should be compared with these levels once the documents are public.
- **Zambia Red Cross drought Early Action Protocol (EAP2024ZM02, March 2025):** it uses a pre-trigger in July when the ECMWF forecast Niño 3.4 for November–January is 0.5 K or more. That is the same El Niño signal this project shows as context. Its later triggers were not readable here.
- **ZMD dry-spell definition:** the 20-day Dec–Feb threshold should be checked against the definition ZMD uses in its dekadal bulletins.
- **Agency names:** recent government releases name the Disaster Risk Management Department (DRMD) in place of DMMU. Use the current name in the dashboard once confirmed.

The rules and checks after review are in `dbt/seeds/alert_level_checks.csv` and in methodology Section 7.
