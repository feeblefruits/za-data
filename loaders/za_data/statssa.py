"""Stats SA tidy tables (built by scripts/statssa_p9115.py from the raw workbooks)."""
from __future__ import annotations

import pandas as pd
from .paths import ROOT

P9115 = ROOT / "derived" / "statssa" / "p9115"
KEYS = ("services", "free_basic", "water_access", "toilets", "indigent")


def p9115_tables() -> pd.DataFrame:
    """One row per sheet of every edition: release, source file, sheet name, title, table_key."""
    return pd.read_csv(P9115 / "tables.csv", dtype={"release_variant": "string"}).fillna({"release_variant": ""})


def p9115_unit(key: str | None = None, releases: list[int] | None = None, latest_only: bool = True) -> pd.DataFrame:
    """Municipality-level P9115 rows, 2005-2023.

    key: one of KEYS to get a core table from every edition (sheet numbers change between editions).
    latest_only: each year appears in two editions (preliminary, then revised); keep the latest edition's
    figure. Applies when key is given.
    """
    if key and key not in KEYS:
        raise ValueError(f"key must be one of {KEYS}")
    files = sorted((P9115 / "unit").glob("*.csv.gz"))
    if releases:
        files = [f for f in files if int(f.name.split("_")[2][:4]) in releases]
    d = pd.concat((pd.read_csv(f, dtype={"muni_code": "string", "district_area": "string"}, low_memory=False)
                   for f in files), ignore_index=True)
    if key:
        d = d[d.table_key == key]
    d = d.merge(p9115_tables()[["table_uid", "release", "release_variant", "table_title"]], on="table_uid")
    if key and latest_only:
        # later edition wins; within 2016, the revised single-year file wins over the main workbook
        council = d.muni_code.fillna(d.province_code + ":" + d.municipality.str.lower().str.replace(r"\W", "", regex=True))
        d = (d.assign(_c=council).sort_values(["release", "release_variant"])
             .drop_duplicates(["_c", "indicator", "year"], keep="last").drop(columns="_c"))
    return d.reset_index(drop=True)


def p9115_services(free_basic: bool = False) -> pd.DataFrame:
    """Wide: one row per council x year (2005-2023), columns water / electricity / sanitation / refuse.

    Counts are consumer units (domestic + non-domestic connections) served by that council. Water and
    sanitation are counted against the water services authority: where that is the district, the local
    council shows 0. muni_code follows the boundaries of the year (see boundary_vintage).
    """
    d = p9115_unit("free_basic" if free_basic else "services")
    d["service"] = d.indicator.str.split("|").str[0].str.strip().str.lower().map(
        lambda s: "water" if s.startswith("water") else "electricity" if s.startswith("elec")
        else "sanitation" if s.startswith("sewer") else "refuse" if s.startswith("solid") else s)
    w = d.pivot_table(index=["muni_code", "municipality", "muni_type", "province_code", "boundary_vintage", "year",
                             "release"], columns="service", values="value", aggfunc="sum").reset_index()
    w.columns.name = None
    return w


def p9115_provincial() -> pd.DataFrame:
    """Province and national series, 2006-2023 (latest edition wins)."""
    d = pd.read_csv(P9115 / "provincial_time_series.csv")
    return d.sort_values("release").drop_duplicates(["series_code", "year"], keep="last").reset_index(drop=True)
