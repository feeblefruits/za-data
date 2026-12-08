# Statistics South Africa

statssa.gov.za blocks automated downloads (bot-protection challenge), so files here are downloaded by hand and added with `scripts/build_manifest.py`.

## `p9115/<edition>/`: Non-financial census of municipalities (P9115)
Folder = edition, named by its data year (year ending 30 June); e.g. the 2023 edition was published March 2025.
Each edition carries two years: the previous year revised (marked `*`) and the new year (preliminary).
Downloaded by hand from https://www.statssa.gov.za/?page_id=1854&PPN=P9115 and the older edition pages, 8 Dec 2026.

| Edition | Unit data (municipality level) | Years | Also |
|---|---|---|---|
| 2006 | `P9115_Unit_data_2005_2006.zip` → `P9115 Unit data_2005_2006.xls` | 2005, 2006 | |
| 2007 | `…2006_2007.zip` → `P9115 Unit data 2006~2007.xls` | 2006, 2007 | |
| 2008 | `…2007_2008.zip` → `P9115 Unit data 2007 and 2008.xls` | 2007, 2008 | |
| 2009 | `…2008_2009.zip` → `P9115 Unit data 2008 and 2009_27 Aug 2010_11h17.xls` | 2008, 2009 | |
| 2010 | `…2009_2010.zip` → `P9115 Unit data 2009 and 2010.xls` | 2009, 2010 | |
| 2011 | `…2010_2011.zip` → `Copy of P9115 Unit data 2010 and 2011_updated_28-08-2012.xls` | 2010, 2011 | release PDF |
| 2012 | `…2011_2012.zip` → `P9115_Unit data.xlsx` | 2011, 2012 | release PDF |
| 2013 | `…2012_2013.zip` → `P9115_Unit data_2013.xlsx` (renamed from `P9115_Unit data.xlsx`) | 2012, 2013 | release PDF |
| 2014 | `P9115_Unit_data_2013_2014.zip` → `P9115_2014_unit data.xlsx` | 2013, 2014 | |
| 2015 | `P9115_unit_data_2015.zip` → `P9115_unit data_2015.xlsx` | 2014, 2015 | release PDF |
| 2016 | `Unit_Data_2016.zip` → `Unit_Data_2016.xlsx` | 2015, 2016 | release PDF |
| 2016 | `revised-single-year/P9115_unit_data_2016.zip` → `P9115_unit_data_2016.xlsx` | 2016 (revised, `2016*`) | a second 2016 file; assumed to be the revision issued with the 2017 edition |
| 2017 | `P9115_unit_data_2017.zip` → `P9115_unit_data_2017.xlsx` | 2017 only | release PDF |
| 2018 | `P9115_Unit_Data_2018.xlsx` | 2017, 2018 | release PDF |
| 2019 | `P9115_Unit_Data_2019_final.xlsx` | 2018, 2019 | release PDF |
| 2020 | `P9115_2020_Unit_Data_2020_final.xlsx` | 2019, 2020 | release PDF, time series 2006–2020 |
| 2021 | `P9115_2021_Unit_Data_Final.xlsx` | 2020, 2021 | release PDF, time series 2006–2021 |
| 2022 | `P9115_2022_Unit_Data.xlsx` | 2021, 2022 | release PDF, time series 2006–2022 |
| 2023 | `Unit data by province and district_2022_2023.xlsx` | 2022, 2023 | release PDF, time series 2006–2023 |

No 2024 edition exists: the survey is under review and no release is planned for 2026.
Release PDFs are held for 2011–2013 and 2015–2023 (provincial tables only).

**Tidy outputs** (`scripts/statssa_p9115.py` → `derived/statssa/p9115/`, described in `datapackage.json`):
- `unit/p9115_unit_<edition>.csv.gz`: every table of every workbook, one row per council × sheet × indicator × year
  (1.43 million rows, 451 sheets). `tables.csv` describes each sheet; `table_key` marks the core tables across editions
  (`services`, `free_basic`, `water_access`, `toilets`, `indigent`), whose sheet numbers change between editions.
- `provincial_time_series.csv`: the four time-series workbooks melted to one row per series × year × edition.
- `unmatched_names.csv`, `fuzzy_matches.csv`: council names left without a code, and those matched by spelling similarity (all checked).
- Loaders: `za_data.statssa.p9115_services()` (one row per council × year, latest edition), `p9115_unit(key=...)`.

**Checks**
- Council coverage of the `services` table: 278 councils for 2013–2016 (full 2011 set), 257 from 2017 (full 2016 set), 255–277 earlier.
- Each edition's revised year, summed over councils, equals Stats SA's national series exactly (2006–2022, all four services);
  for the 2020–2023 editions both years equal that edition's own time series.
- With the latest edition per year, coded councils sum to the national totals exactly from 2013; 2005–2012 fall short by
  0.2–6.7% because pre-2011 councils without a code are left out (see below).

**Quirks**
- **Who provides the service matters.** Water and sanitation are counted against the water services authority. Where that is
  the district (e.g. Alfred Nzo for Umzimvubu), the local council shows 0. Compare like with like, or aggregate to WSA.
- Consumer units are domestic + non-domestic connections, not households; electricity excludes Eskom-supplied areas.
- **Boundaries** (`boundary_vintage`): years to June 2011 use the 2006 demarcation, 2012–2016 the 2011 one, 2017 on the 2016 one.
  Codes are matched against councils that had audit records in that year (Treasury), so a code always means the council of that time.
- Pre-2011 councils absent from Treasury's list stay uncoded (`unmatched_names.csv`): e.g. Kungwini, Nokeng tsa Taemane and
  Metsweding (absorbed into Tshwane in 2011), the old Kagisano and Molopo, Motheo, Bophirima and others. Stats SA still lists
  some of them in the years to June 2012–13.
- Older workbooks have typos in council names ("MUNICPALITY", "DISTIRCT", "VALLEYLOCAL"); handled by normalisation and a strict
  fuzzy match within province (`fuzzy_matches.csv`).
- Missing values are shown as `.`, `~` or `-` in the source and left empty.
- Table 2.2 (staff by department) sometimes omits the province heading; the council's province from the rest of the workbook is used.

## `census-services/<year>/`: household access to services
Census 2011, Community Survey 2016, Census 2022, tabulated by local municipality on 2016 boundaries (SuperWEB, https://superweb.statssa.gov.za).
Main source of water / piped water, toilet facility, refuse disposal, energy for lighting: household counts.
Census 2022 had a large undercount; use shares of households, not counts. CS 2016 is a sample survey (wide margins in small councils).
