# Statistics South Africa

statssa.gov.za blocks automated downloads (bot-protection challenge), so files here are downloaded by hand and added with `scripts/build_manifest.py`.

## `p9115/<data-year>/`: Non-financial census of municipalities (P9115)
Folder = data year (year ending 30 June), not publication year (the 2023 release was published March 2025).

| Folder | Files | Level |
|---|---|---|
| 2011, 2012, 2013, 2015–2022 | statistical release PDF | province |
| 2023 | release PDF; `Unit data by province and district_2022_2023.xlsx`; `P9115__Time series 2006-2023_ by province_final.xlsx` | municipality (2022, 2023); province (2006–2023) |

Still wanted: the unit-data Excel files of earlier releases (two years each; e.g. "Unit data 2013 and 2014" on the
2014 edition page https://statssa.gov.za/?PPN=P9115&SCH=6343&page_id=1854). No release is planned in 2026 (survey under review).

**Tidy outputs** (`scripts/statssa_p9115.py` → `derived/statssa/p9115/`, described in `datapackage.json`):
- `unit_data.csv`: every table of every unit-data workbook, one row per municipality × table × indicator × year.
  257 councils (205 local, 8 metro, 44 district) matched to Demarcation Board codes. Check: summed over councils, Table 3
  equals the national series exactly for 2022 and 2023.
- `provincial_time_series.csv`: the time-series workbook melted to one row per series × year.

**Quirks**
- **Who provides the service matters.** Water and sanitation are counted against the water services authority. Where that is
  the district (e.g. Alfred Nzo for Umzimvubu), the local council shows 0. Compare like with like, or aggregate to WSA.
- Consumer units are domestic + non-domestic connections, not households; electricity excludes Eskom-supplied areas.
- Some sheets still use pre-2016 names (Siyanda, Sisonke, Mbizana, Mookgopong/Modimolle); these map to the current council.
- Table 10 has no year heading; its year is set to the release year (`year_from_release`).
- Table numbering changes between releases; match on `table_title`, not `table_id`, across releases.

Landing page: https://www.statssa.gov.za/?page_id=1854&PPN=P9115 (year selector top right).
Annual survey of every municipality, year ending 30 June: consumer units receiving water, electricity, sewerage/sanitation and solid-waste services; free basic services; indigent households.
Municipality-level unit data is published as Excel for recent releases ("Unit data by province and district"); for older years it is "available on request".

## `census-services/<year>/`: household access to services
Census 2011, Community Survey 2016, Census 2022, tabulated by local municipality on 2016 boundaries (SuperWEB, https://superweb.statssa.gov.za).
Main source of water / piped water, toilet facility, refuse disposal, energy for lighting: household counts.
Census 2022 had a large undercount; use shares of households, not counts. CS 2016 is a sample survey (wide margins in small councils).
