"""Stats SA tidy tables (built by scripts/statssa_p9115.py from the raw Excel files)."""
import pandas as pd
from .paths import ROOT

P9115 = ROOT / "derived" / "statssa" / "p9115"

# Table ids in the unit-data workbooks (2022-23 release numbering; older releases number differently)
SERVICES = "Table 3"        # consumer units receiving water / electricity / sewerage & sanitation / solid waste
FREE_BASIC = "Table 9"      # domestic consumer units receiving free basic services
WATER_ACCESS = "Table 4"    # water delivery point: inside yard, <200 m, >200 m
TOILETS = "Table 5"         # toilet types, incl. bucket system
INDIGENT = "Table 12"       # indigent households identified and beneficiaries


def p9115_unit(table_id: str | None = None, latest_only: bool = True) -> pd.DataFrame:
    """Municipality-level P9115 rows. latest_only keeps, for each year, the most recent release's figure."""
    d = pd.read_csv(P9115 / "unit_data.csv", dtype={"muni_code": "string"})
    if table_id:
        d = d[d.table_id == table_id]
    if latest_only:
        d = d.sort_values("release").drop_duplicates(["table_title", "muni_code", "indicator", "year"], keep="last")
    return d.reset_index(drop=True)


def p9115_services(free_basic: bool = False) -> pd.DataFrame:
    """Wide: one row per municipality x year, columns water / electricity / sanitation / refuse (consumer units)."""
    d = p9115_unit(FREE_BASIC if free_basic else SERVICES)
    w = d.pivot_table(index=["muni_code", "municipality", "muni_type", "province_code", "year"],
                      columns="indicator", values="value").reset_index()
    w.columns.name = None
    return w.rename(columns={"Water": "water", "Electricity": "electricity",
                             "Sewerage and sanitation": "sanitation", "Solid waste management": "refuse"})


def p9115_provincial() -> pd.DataFrame:
    """Province and national series, 2006 onward (latest release wins)."""
    d = pd.read_csv(P9115 / "provincial_time_series.csv")
    return d.sort_values("release").drop_duplicates(["series_code", "year"], keep="last").reset_index(drop=True)
