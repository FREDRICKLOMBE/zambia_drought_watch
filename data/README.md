# Data

Files in this folder are downloaded or generated locally and are not committed (see `.gitignore`). CHIRPS rasters and database dumps are too large for GitHub.

| Subfolder | Contents | Source |
| --- | --- | --- |
| `raw/chirps/` | CHIRPS v3 monthly, dekadal, and daily files clipped to Zambia | https://data.chc.ucsb.edu/products/CHIRPS/v3.0/ |
| `raw/boundaries/` | geoBoundaries Zambia ADM1 and ADM2 GeoJSON | https://www.geoboundaries.org/api/current/gbOpen/ZMB/ |
| `raw/landcover/` | ESA WorldCover tiles for Zambia | https://esa-worldcover.org/ |
| `raw/reports/` | ReliefWeb API responses (JSON) and other permitted report sources | https://apidoc.reliefweb.int/ |
| `reference/` | District name crosswalk and the drought-declared district list (**committed**, because they are built by hand and cannot be regenerated) | Built by hand |
| `processed/` | District-month and district-dekad tables ready to load into PostgreSQL | Pipeline output |

Record the access date for every download, because the CHIRPS citation asks for it and Preliminary files are revised.
