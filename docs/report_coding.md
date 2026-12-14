# Impact report coding (methodology Section 8)

The impact reports are listed and coded by hand in `data/reference/impact_reports.csv`, one row per report. Check the file with:

```
python -m zdw.reports check
```

It lists errors (which must be fixed) and warnings (such as reports not coded yet).

## How reports are collected

The two searches below define which reports are considered. Run them either through the ReliefWeb API (faster, and repeatable) or by hand in a browser.

**With the API.** Put the project's approved appname in `.env` as `RELIEFWEB_APPNAME`, then:

```
python -m zdw.reliefweb search
```

This runs both searches (one API call each) and saves the results to `data/raw/reliefweb/search_impact.csv` and `search_early_warning.csv`. It lists any result not yet in `impact_reports.csv`, and any listed report the search no longer returns. Add `--add` to put the new results in the file with `include = maybe`, ready for a decision. To read reports while coding or checking them:

```
python -m zdw.reliefweb fetch            # page text of every yes/maybe report
python -m zdw.reliefweb fetch R097 --pdf # one report, with its PDF attachments
```

The text goes to `data/raw/reliefweb/reports/<report_id>.md`, and PDFs next to it. They stay on your computer (`data/` is not committed). ReliefWeb allows 1000 API calls a day; a full fetch of about 50 reports uses about 50.

**By hand.**

1. **Search ReliefWeb in your browser.** Searching by hand is normal personal use, and ReliefWeb's robots rules block automated paging through search pages, so use the API, not a scraper, for anything automatic. Two searches cover the two lists:
   - **Impact reports.** Primary country Zambia, disaster type drought, English, original publication date 1 Oct 2023 to 30 Jun 2024, and five formats (Analysis, Appeal, Assessment, News and Press Release, Situation Report). [Open this search](https://reliefweb.int/updates?advanced-search=%28PC256%29_%28C256%29_%28DT4672%29_%28L267%29_%28DO20231001-20240630%29_%28F3.F4.F5.F8.F10%29)
   - **Early warnings.** The same, but with Zambia as *any* country, not only the primary one, and dates 1 Oct 2023 to 29 Feb 2024, the day of the national declaration. Most warnings before the declaration were regional (Southern Africa El Niño), so Zambia was not their primary country. [Open this search](https://reliefweb.int/updates?advanced-search=%28C256%29_%28DT4672%29_%28L267%29_%28DO20231001-20240229%29_%28F3.F4.F5.F8.F10%29)
2. **Open each relevant result and copy its URL** into a new row. Skip results that are not about drought in Zambia (cholera bulletins and refugee plans often carry the drought tag), or list them with `include = no` and a reason.
3. **Other sources** (for example IFRC GO appeal documents) go in the same file. Use the document's own URL and fill in the dates and source by hand.

Full report text is kept only on your computer, not in Git. ReliefWeb's terms allow copying for personal, non-commercial use but not redistributing or compiling the material, and the API is covered by the same terms. This file holds only citation details and your own coding.

When the API was set up (December 2026), both searches returned exactly the reports already listed: 48 impact and 72 early-warning results, with no new ones.

## Columns

Dates are always `YYYY-MM-DD`. Lists of names are separated by semicolons (`;`), for example `Southern;Western`.

### Identification

| Column | Values | What to enter |
| --- | --- | --- |
| `report_id` | `R001`, `R002`, … | A unique ID. Never reuse one. |
| `list` | `impact` or `early_warning` | `impact`: reports of what happened in Zambia (crops, livestock, water, food security). `early_warning`: warnings before or around the declaration, usually regional. |
| `include` | `yes`, `no`, or `maybe` | Whether the report is used. Keep excluded reports in the file so the selection can be checked. |
| `exclude_reason` | text | Required when `include` is `no`. For example: "cholera bulletin, no drought content". |
| `url` | URL | The report page (ReliefWeb) or the document itself. |
| `title` | text | As published. |
| `source_org` | text | The organisation that wrote it, as ReliefWeb shows it (for example `OCHA`, `Govt. Zambia`). |
| `content_format` | `Analysis`, `Appeal`, `Assessment`, `News and Press Release`, `Situation Report`, `Other` | As ReliefWeb shows it. |
| `document_date` | date, optional | The date printed on the document, if it differs from the publication date. For example, a situation report "as of 19 April" posted on 4 May. |
| `original_publication_date` | date | ReliefWeb's "Originally published" date. |
| `reliefweb_posted_date` | date, optional | ReliefWeb's "Posted" date. It is often weeks later, so never use it for lead time. |

### Hand-coded

Fill these in after reading the report.

| Column | Values | What to enter |
| --- | --- | --- |
| `geographic_level` | `regional`, `national`, `province`, `district` | The most detailed level the report describes. `regional` means Southern Africa or several countries. |
| `provinces_named` | province names | Provinces the report names as affected. Use the official names (`Central`, `Copperbelt`, `Eastern`, `Luapula`, `Lusaka`, `Muchinga`, `North-Western`, `Northern`, `Southern`, `Western`). |
| `districts_named` | district names | Districts the report names as affected, spelled as in the boundary data. Add other spellings to `district_name_crosswalk.csv`. |
| `impact_crops` | `yes`, `no`, or blank | The report describes crop damage or loss (for example maize). |
| `impact_livestock` | `yes`, `no`, or blank | Livestock deaths, poor condition, or distress sales. |
| `impact_pasture` | `yes`, `no`, or blank | Pasture or grazing deterioration. |
| `impact_water` | `yes`, `no`, or blank | Falling water levels, dry water points, or water shortages. |
| `impact_food_security` | `yes`, `no`, or blank | Food insecurity, IPC phases, or people in need of food assistance. |
| `period_start`, `period_end` | dates | The period the report covers. If it gives only a month, use the first and last day of that month. |
| `date_type` | `publication` or `onset` | `onset` if the report states when the impact began; otherwise `publication`. |
| `reported_onset_date` | date | Required when `date_type` is `onset`: when the report says the impact began. If it gives only part of a month, use the start of that dekad: "early January" is the 1st, "mid-January" the 11th, "late January" the 21st. |
| `key_facts` | text | Short notes **in your own words and numbers**, for example "6.6 million people in need; 84 districts affected". Do not paste passages from the report. |
| `coder`, `coded_on` | initials, date | Who coded the row, and when. |

## Rules

- **Which date counts for lead time:** `reported_onset_date` if `date_type` is `onset`; otherwise `document_date` if given, else `original_publication_date`. Most reports give only a publication date, so the impact timeline is approximate (README, Limitations).
- **Geography:** code the level the report itself uses. A national report that names no provinces is `national` with both name columns empty. Never spread a regional or national statement to districts.
- **Blank vs `no`:** `no` means the report discusses the topic and reports no impact; blank means the report does not discuss it.
- **District names:** the official list is in `data/processed/district_cropland_summary.csv`. When a report uses another spelling, add a crosswalk row (`alias`, `district_name`, `note`) instead of changing the report's coding.
- **Early warnings:** the impact columns record only what a report says has *already* happened. Put forecasts and expected impacts in `key_facts` after the word `Anticipated:`, and observed conditions after `Observed:` when both appear. A regional report that does not name Zambia in the part you read gets the note "does not name Zambia" (or "do not name Zambia") in `key_facts`, so it can be treated separately when lead times are worked out.
- **Excluding warnings:** an early-warning report is excluded when what you read gives no drought warning that covers Zambia, for example a price report that puts Zambia's price rises down to currency weakness.

## AI-assisted drafting

To list the rows still to check: `python -m zdw.reports drafts`. When you have checked a row against its report and found it correct, stamp your initials and today's date on it without editing the file by hand:

```
python -m zdw.reports confirm R002 R016 R023 --coder FL
```

Rows you want to change are edited by hand first (then confirmed, or given your initials directly). `confirm` refuses AI coder names and rows that are excluded or not coded.

The first coding of the reports listed by 14 December 2026 was drafted by Claude, an AI assistant, from the summary text on each ReliefWeb report page (not the attached PDFs). Those rows have `coder = Claude (draft)`. Each one is checked against the report by a person, who corrects it and then replaces the coder with their own initials and updates `coded_on`. Rows still marked `Claude (draft)` have not been checked and should not be used in results.
