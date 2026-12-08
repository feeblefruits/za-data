# Statistics South Africa

statssa.gov.za blocks automated downloads (bot-protection challenge), so files here are downloaded by hand and added with `scripts/build_manifest.py`.

## `p9115/<release-year>/`: Non-financial census of municipalities (P9115)
Landing page: https://www.statssa.gov.za/?page_id=1854&PPN=P9115 (year selector top right).
Annual survey of every municipality, year ending 30 June: consumer units receiving water, electricity, sewerage/sanitation and solid-waste services; free basic services; indigent households.
Municipality-level unit data is published as Excel for recent releases ("Unit data by province and district"); for older years it is "available on request".

## `census-services/<year>/`: household access to services
Census 2011, Community Survey 2016, Census 2022, tabulated by local municipality on 2016 boundaries (SuperWEB, https://superweb.statssa.gov.za).
Main source of water / piped water, toilet facility, refuse disposal, energy for lighting: household counts.
Census 2022 had a large undercount; use shares of households, not counts. CS 2016 is a sample survey (wide margins in small councils).
