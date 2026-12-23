# Open the interactive Tableau replay

Open `Zambia_Drought_Watch_Replay.twb` in Tableau Public or Tableau Desktop. Select the **2023-24 drought replay** dashboard tab. Use **Alert date** and **Province choice** on the right. Select a district on the map to display its rainfall history. Clear the selection by clicking the map background.

The workbook connects to the CSV and GeoJSON files in `data/tableau`. Its connection paths currently point to the project folder on the original Windows computer. If you move the repository, use Tableau's connection prompts to locate the files in your own `data/tableau` folder.

The replay shows observed rainfall and proposed checks. Field impacts require separate documented evidence.

## Drought Watch overview

The **Drought Watch overview** tab follows the layout of `zambia_drought_watch_dashboard.html`: headline counts (Watch or higher, Warning or higher, Alert, below P20), the alert map beside the top 10 follow-up districts, the selected district's rainfall history beside its crop, pasture and water checks, and the province share-below-P20 heatmap. Alert date, Province choice and Sector choice (Crops, or Pasture and water) sit in the right-hand panel. Click a district on the map to fill the history and checks.
