# Demo: Kalabo district (Western Province) through the 2023-24 season

Produced by `python -m zdw.demo --district Kalabo`. Alerts as the dashboard would have issued them on the 3rd of each month, from observed rainfall only (methodology Section 7), with the checks each level calls for. The replay uses CHIRPS Final data in place of the Preliminary data an operational run would use (Section 4).

## Summary

- **First levels:** Watch 2023-12-03, Warning 2023-12-03, Alert 2024-02-03; that is 12.6, 12.6 and 3.7 weeks before the national declaration on 2024-02-29.
- **Declaration list:** declared drought-affected (people in need: 50-80k).
- **Deficit, cropland rainfall (crops):** below P20 from 2023-11 (visible 2023-12-03), below P10 from 2023-11; 6 of 7 months below P20, longest run 6.
- **Deficit, whole-district rainfall (pasture, water):** below P20 from 2023-11 (visible 2023-12-03), below P10 from 2023-11; 6 of 7 months below P20, longest run 6.
- **Reports:** 11 checked reports name Kalabo or Western Province; 2 name Kalabo itself (first: R031).

## Month by month

| Alert date | Level | Observed total (mm) | P20 / P10 (mm) | Months below P20 | Dec-Feb dry spell (days) | Triggers | Crop checks | Pasture checks | Water checks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-10-03 | **None** |  |  |  |  | no indicator: Aug-Oct is dry season (Section 3) | No field action | No field action | No field action |
| 2023-11-03 | **None** | 21 | 17 / 14 | 0 |  |  | No field action | No field action | No field action |
| 2023-12-03 | **Warning** | 78 | 103 / 95 | 1 |  | observed deficit < P20; observed deficit < P10 | Field crop checks | Field pasture checks; fodder stock checks and start sourcing feed; check livestock prices against normal for the season | Check water points are working and record levels |
| 2024-01-03 | **Warning** | 231 | 253 / 213 | 2 | 0 | observed deficit < P20; 2 months below P20 | Field crop checks | Field pasture checks; fodder stock checks and start sourcing feed; check livestock prices against normal for the season | Check water points are working and record levels |
| 2024-02-03 | **Alert** | 346 | 414 / 397 | 3 | 10 | observed deficit < P20; observed deficit < P10; 3 months below P20 | Prioritised crop visits from the ranked list; escalate to the District Disaster Management Committee and DMMU with evidence of crop impacts | Prioritised pasture and livestock visits; prepare small-scale feed provision; record evidence of livestock impacts | Prioritised water-point visits; prepare water-system repairs; record evidence of water impacts |
| 2024-03-03 | **Alert** | 340 | 471 / 410 | 4 | 10 | observed deficit < P20; observed deficit < P10; 4 months below P20 | Prioritised crop visits from the ranked list; escalate to the District Disaster Management Committee and DMMU with evidence of crop impacts | Prioritised pasture and livestock visits; prepare small-scale feed provision; record evidence of livestock impacts | Prioritised water-point visits; prepare water-system repairs; record evidence of water impacts |
| 2024-04-03 | **Alert** | 240 | 453 / 410 | 5 | 10 | observed deficit < P20; observed deficit < P10; 5 months below P20 | Prioritised crop visits from the ranked list; escalate to the District Disaster Management Committee and DMMU with evidence of crop impacts | Prioritised pasture and livestock visits; prepare small-scale feed provision; record evidence of livestock impacts | Prioritised water-point visits; prepare water-system repairs; record evidence of water impacts |

## Reports naming Kalabo or Western Province

Weeks = report published minus Kalabo's first alert (2023-12-03); positive = the alert came first.

| Report | Published | Names | Sectors | Weeks after Kalabo's first alert | Key facts (our coding) |
| --- | --- | --- | --- | --- | --- |
| R054 WFP (early warning) | 2024-02-27 | province | - | 12.3 | Late onset, erratic rain and a prolonged dry spell since late January; driest February on record (since 1981) over most of Zambia; North-Western and Western provinces abnormally dry on the 3-month SPI; Zambia named as an area of concern. Anticipated: severe fall in Zambia's maize yields and the dry spell continuing into March |
| R038 UNICEF (impact) | 2024-03-04 | province | crops, food security, water | 13.1 | About 6 million people (1 million households) in 84 districts of 7 provinces affected; over 3 million children at greater risk; follows the cholera outbreak that began in Oct 2023 |
| R031 IFRC (impact) | 2024-04-02 | district | crops, food security, pasture, water | 17.3 | Dry spells from 20 Jan, at the peak of the rains; 8 provinces affected, 86 districts; about 1 of 2.2 million ha of maize hit (affected maize in Mazabuka); pasture drying; boreholes, wells and rivers drying, Kariba levels expected to keep falling; food prices up; worst: Kalabo, Senanga, Sikongo, Shangombo, Sioma, Zambezi (IPC 4); DREF targets Gwembe and Sinazongwe; Lunga, Milengi, Rufunsa, Lupososhi, Mwansabombwe in IPC 4 but not drought-affected |
| R030 Save the Children (impact) | 2024-04-03 | province | crops, food security, livestock, water | 17.4 | 7 of 10 provinces hit; rains failed for 9 straight weeks; about 1 million of 2.2 million ha lost; families selling livestock; streams, wells and flood plains dried up; over 1 million children facing severe food shortage |
| R024 WFP (impact) | 2024-04-25 | province | crops, food security, livestock, water | 20.6 | Late, drier-than-normal start (Oct-Dec); 84 of 116 districts in 7 provinces had under half their usual rain; February driest and hottest since 1981; about 1 million ha of maize destroyed; livestock and fisheries hit by drying water sources; 6.05 million food insecure in 79 districts; maize and mealie meal scarce and dearer |
| R002 Govt. Zambia (impact) | 2024-05-04 | province | crops, food security, pasture, water | 21.9 | Rainfall deficits in 7 provinces; prolonged dry spells since 20 Jan 2024; 58,000 in IPC 4 and 1.9 million in IPC 3; 67 of 76 assessed districts are IPC 3 hotspots; US$941 million needed |
| R003 OCHA (impact) | 2024-05-07 | district | crops, food security, livestock, pasture, water | 22.3 | Over 9 million people in 84 districts affected; cereal output forecast down by about half; 4 provinces most affected (58% of maize output); food inflation 14.2% in Dec 2023; 7 priority districts named: Rufunsa, Zambezi, Kalabo, Shangombo, Senanga, Sioma, Sikongo |
| R004 IFRC (impact) | 2024-05-27 | province | crops, food security, livestock, pasture, water | 25.1 | Over 1 million ha of cropland affected; Feb 2024 driest and hottest month since 1981; 6.6 million need aid; 44% of livestock keepers report less pasture and 39% longer trips to water; Red Cross targets Sinazongwe, Siavonga, Chirundu, Chikankata and Shangombo; Sioma named as an IPC 4 district |
| R016 Govt. USA (impact) | 2024-06-06 | province | crops, food security, water | 26.6 | Maize output expected to fall by 40-60% in 2024/25; 84 districts in 7 provinces (about 75% of normal maize output) hit by prolonged dry spells since mid-January; almost 1 million ha destroyed; about 1 million tonnes of imports needed |
| R013 UNICEF (impact) | 2024-06-21 | province | food security | 28.7 | May 2024 SMART survey: about 52,000 under-5s in the 84 drought districts projected to fall into severe wasting within 12 months, 276,000 into moderate wasting; over 88% of Western households facing hunger; Southern wasting 6.2%, double the 2019-20 drought |
| R007 WFP (impact) | 2024-06-30 | province | crops, food security | 30.0 | 6.6 million in need; WFP targets 1.2 million people in 23 worst-hit districts; crop failure on about 1 million of 2.2 million ha; March rapid assessment: 2.9 million food insecure in 27 districts; food basket cost up 41% from March to June |

## How to show it on the dashboard

1. **Field follow-up** dashboard, Alert map: set the month filter to each alert date in turn and select Kalabo; the District history sheet shows its rainfall against P20 and P10.
2. The 2023-24 follow-up list shows its level, triggers and the crop, pasture and water checks.
3. The **2023-24 timeline** sheet shows the same months against the early warnings, the impact reports by sector and the declaration.
