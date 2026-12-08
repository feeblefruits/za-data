"""Convert Stats SA P9115 (Non-financial census of municipalities) Excel files to tidy CSV.

Inputs  sources/statssa/p9115/<year>/Unit data by province and district_<y0>_<y1>.xlsx   (municipality level)
        sources/statssa/p9115/<year>/P9115__Time series ... by province_final.xlsx        (province level)
Outputs derived/statssa/p9115/unit_data.csv            one row per municipality x table x indicator x year
        derived/statssa/p9115/provincial_time_series.csv
        derived/statssa/p9115/datapackage.json          Frictionless Data Package describing both

    .venv/bin/python scripts/statssa_p9115.py

Municipality names are matched to Municipal Demarcation Board codes using the Treasury
municipalities list (sources/treasury/municipal-money/*/municipalities.json); unmatched names are
reported and left with an empty muni_code.
"""
from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources" / "statssa" / "p9115"
OUT = ROOT / "derived" / "statssa" / "p9115"

PROVINCES = {
    "Western Cape": "WC", "Eastern Cape": "EC", "Northern Cape": "NC", "Free State": "FS",
    "KwaZulu-Natal": "KZN", "North West": "NW", "Gauteng": "GT", "Mpumalanga": "MP", "Limpopo": "LIM",
    "South Africa": "ZA",
}
YEAR = re.compile(r"^(20\d\d)(\.0)?(\*?)$")


def norm(name: str) -> str:
    """Comparable municipality name: lower case, no type suffix, no punctuation."""
    n = str(name).lower()
    n = re.sub(r"\b(local|metropolitan|district) municipality\b", "", n)
    n = re.sub(r"\bmunicipality\b", "", n)
    n = re.sub(r"^city of ", "", n)
    n = n.replace("!", "").replace("ǃ", "")
    return re.sub(r"[^a-z]", "", n)


def muni_type(name: str) -> str:
    n = str(name).lower()
    if "metropolitan" in n:
        return "metro"
    if "district municipality" in n:
        return "district"
    return "local"


def treasury_lookup() -> dict[tuple[str, str], str]:
    f = sorted((ROOT / "sources" / "treasury" / "municipal-money").glob("*/municipalities.json"))[-1]
    d = pd.json_normalize(json.load(open(f))["data"])
    # Treasury codes current councils KZ / LP and councils abolished in 2016 KZN / LIM: current ones win
    prov_fix = {"KZ": "KZN", "LP": "LIM", "GP": "GT"}
    d["pc"] = d["municipality.province_code"].map(lambda c: prov_fix.get(c, c))
    d["old"] = d["municipality.province_code"].isin(["KZN", "LIM"])
    out = {}
    for _, r in d.sort_values("old", ascending=False).iterrows():  # current councils written last
        name = re.sub(r"\s*\((NC|MP|NW|FS|EC)\)$", "", r["municipality.name"])
        out[(r.pc, norm(name))] = r["municipality.demarcation_code"]
    return out


# Stats SA name (normalised by norm()) -> Municipal Demarcation Board code, where names differ from
# Treasury's list or the council is missing from it. Old names that Stats SA still uses on some sheets
# map to the current council.
MANUAL = {
    "capewinelands": "DC2", "intsikayethu": "EC135", "ngquzahill": "EC153", "mhlontlo": "EC156",
    "mbizana": "EC443", "solplaatjie": "NC091", "khima": "NC067", "siyanda": "DC8", "zfmgcawu": "DC8",
    "thabomofutsanyane": "DC19", "umfolozi": "KZN281", "umgungundhlovu": "DC22", "ubuhlebezwe": "KZN434",
    "umzimkulu": "KZN435", "drnkosasanadlaminizuma": "KZN436", "thebighlabisa": "KZN276", "sisonke": "DC43",
    "nqutu": "KZN242", "mahikeng": "NW383", "bojanala": "DC37", "randwest": "GT485", "thembisile": "MP315",
    "drpixleykaisakaseme": "MP304", "fetakgomotubatse": "LIM476", "fetakgomogreatertubatse": "LIM476",
    "mookgopongmodimolle": "LIM368",
}


def parse_sheet(path: Path, sheet: str) -> pd.DataFrame:
    d = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    d = d.loc[:, d.notna().sum() >= 3]  # some sheets are 16 384 columns wide, with stray cells at the edge
    d.columns = range(d.shape[1])
    title = str(d.iloc[0, 0]).strip()
    rows, province, i = [], None, 0
    while i < len(d):
        c0 = d.iloc[i, 0]
        s0 = str(c0).strip() if pd.notna(c0) else ""
        if s0 in PROVINCES and d.iloc[i, 1:].isna().all():
            province = s0
        if s0.startswith("Province/") or s0 == "District":
            h = i
            j = h + 1
            while j < len(d) and pd.isna(d.iloc[j, 1]):
                j += 1
            header = d.iloc[h:j].copy()
            header.iloc[:, 2:] = header.iloc[:, 2:].T.ffill().T  # spread merged cells right
            cols = {}
            for c in range(2, d.shape[1]):
                parts, year, revised = [], None, False
                for v in header[c]:
                    if pd.isna(v):
                        continue
                    m = YEAR.match(str(v).strip())
                    if m:
                        year, revised = int(m[1]), bool(m[3])
                    elif str(v).strip() not in parts:
                        parts.append(" ".join(str(v).split()))
                if parts or year:
                    cols[c] = (" | ".join(parts), year, revised)
            district = None
            k = j
            while k < len(d):
                a, b = d.iloc[k, 0], d.iloc[k, 1]
                sa = str(a).strip() if pd.notna(a) else ""
                if sa.lower().startswith("total") or (sa and pd.isna(b)):
                    break
                if sa:
                    district = sa
                if pd.notna(b):
                    for c, (label, year, revised) in cols.items():
                        rows.append({
                            "province": province, "district_area": district, "municipality": " ".join(str(b).split()),
                            "indicator": label, "year": year, "revised": revised, "value_raw": d.iloc[k, c],
                        })
                k += 1
            i = k
        i += 1
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out.insert(0, "table_title", title)
    out.insert(0, "table_id", sheet.strip())
    out["value"] = pd.to_numeric(out.value_raw, errors="coerce")
    return out


def unit_data() -> pd.DataFrame:
    lookup = treasury_lookup()
    frames = []
    for path in sorted(SRC.glob("*/Unit data*.xlsx")):
        release = int(path.parent.name)
        for sheet in pd.ExcelFile(path).sheet_names:
            t = parse_sheet(path, sheet)
            if len(t):
                t.insert(0, "release", release)
                t.insert(1, "source_file", path.relative_to(ROOT).as_posix())
                frames.append(t)
    d = pd.concat(frames, ignore_index=True)
    d["year_from_release"] = d.year.isna()  # e.g. Table 10 has no year heading: it is the release year
    d["year"] = d.year.fillna(d.release).astype(int)
    d["province_code"] = d.province.map(PROVINCES)
    d["muni_type"] = d.municipality.map(muni_type)
    key = d.municipality.map(norm)
    d["muni_code"] = [MANUAL.get(k) or lookup.get((p, k)) for p, k in zip(d.province_code, key)]
    miss = d.loc[d.muni_code.isna(), ["province_code", "municipality"]].drop_duplicates()
    if len(miss):
        print(f"unmatched municipality names ({len(miss)}):")
        print(miss.to_string(index=False))
    text = d.value.isna() & d.value_raw.notna()
    if text.any():
        print("non-numeric cells:", d.loc[text, "value_raw"].astype(str).value_counts().head(10).to_dict())
    cols = ["release", "source_file", "table_id", "table_title", "province", "province_code", "district_area",
            "municipality", "muni_code", "muni_type", "indicator", "year", "year_from_release", "revised", "value"]
    return d[cols]


def time_series() -> pd.DataFrame:
    frames = []
    for path in sorted(SRC.glob("*/P9115__Time series*.xlsx")):
        d = pd.read_excel(path, header=0, dtype=object)
        d.columns = [str(c).strip() for c in d.columns]
        year_cols = [c for c in d.columns if YEAR.match(c)]
        meta = {"H03": "series_code", "H04": "table_title", "H05": "department", "H06": "section",
                "H07": "dimension", "H08": "indicator", "H13": "province", "H17": "unit"}
        long = d.melt(id_vars=list(meta), value_vars=year_cols, var_name="year_raw", value_name="value_raw")
        long = long.rename(columns=meta)
        for c in meta.values():
            long[c] = long[c].astype("string").str.strip()
        long["year"] = long.year_raw.str.extract(r"(20\d\d)")[0].astype(int)
        long["preliminary"] = long.year_raw.str.endswith("*")
        long["value"] = pd.to_numeric(long.value_raw, errors="coerce")
        long["province_code"] = long.province.map(PROVINCES)
        long["release"] = int(path.parent.name)
        long["source_file"] = path.relative_to(ROOT).as_posix()
        frames.append(long)
    d = pd.concat(frames, ignore_index=True)
    return d[["release", "source_file", "series_code", "section", "table_title", "department", "dimension",
              "indicator", "province", "province_code", "unit", "year", "preliminary", "value"]]


def field(name, typ, desc, **kw):
    f = {"name": name, "type": typ, "description": desc}
    if kw:
        f["constraints"] = kw
    return f


def datapackage(unit_rows: int, ts_rows: int) -> dict:
    common = [
        field("release", "integer", "Data year of the P9115 release the figure comes from (year ending 30 June)"),
        field("source_file", "string", "Raw file in this repository"),
    ]
    return {
        "name": "statssa-p9115",
        "title": "Stats SA P9115: Non-financial census of municipalities (tidy)",
        "description": "Annual census of all municipalities: services provided, consumer units served, free basic "
                       "services, indigent households, staffing. Years end 30 June. Converted from Stats SA Excel "
                       "releases by scripts/statssa_p9115.py.",
        "homepage": "https://www.statssa.gov.za/?page_id=1854&PPN=P9115",
        "licenses": [{"name": "Stats SA terms of use", "path": "https://www.statssa.gov.za/?page_id=425"}],
        "sources": [{"title": "Statistics South Africa", "path": "https://www.statssa.gov.za"}],
        "resources": [
            {
                "name": "unit_data", "path": "unit_data.csv", "format": "csv", "mediatype": "text/csv",
                "description": f"Municipality level, {unit_rows:,} rows. One row per municipality x table x indicator x year.",
                "schema": {"fields": common + [
                    field("table_id", "string", "Sheet name in the source workbook, e.g. 'Table 3'"),
                    field("table_title", "string", "Full table title"),
                    field("province", "string", "Province name"),
                    field("province_code", "string", "WC EC NC FS KZN NW GT MP LIM"),
                    field("district_area", "string", "District (or metro) area as labelled by Stats SA"),
                    field("municipality", "string", "Municipality name as labelled by Stats SA"),
                    field("muni_code", "string", "Municipal Demarcation Board code (e.g. CPT, WC014, DC1), matched by name"),
                    field("muni_type", "string", "local, district or metro", enum=["local", "district", "metro"]),
                    field("indicator", "string", "Column headings joined with ' | ', e.g. 'Water' or 'Flush toilets connected to public sewerage system'"),
                    field("year", "integer", "Year ending 30 June"),
                    field("year_from_release", "boolean", "The table has no year heading; year set to the release year"),
                    field("revised", "boolean", "Figure marked * (revised) in the source"),
                    field("value", "number", "Count (consumer units, households, posts or municipalities)"),
                ], "primaryKey": ["release", "table_id", "muni_code", "municipality", "indicator", "year"]},
            },
            {
                "name": "provincial_time_series", "path": "provincial_time_series.csv", "format": "csv",
                "mediatype": "text/csv",
                "description": f"Province and national totals, 2006 onward, {ts_rows:,} rows.",
                "schema": {"fields": common + [
                    field("series_code", "string", "Stats SA series code (H03)"),
                    field("section", "string", "Employment Section, Services, Free Basic Services, Indigent Households"),
                    field("table_title", "string", "Table title (H04)"),
                    field("department", "string", "Municipal department, for employment series (H05)"),
                    field("dimension", "string", "H07"),
                    field("indicator", "string", "H08, e.g. 'Water', 'Free Basic Electricity'"),
                    field("province", "string", "Province or 'South Africa'"),
                    field("province_code", "string", "WC EC NC FS KZN NW GT MP LIM, ZA for national"),
                    field("unit", "string", "Actual figures / Consumer units / Households"),
                    field("year", "integer", "Year ending 30 June"),
                    field("preliminary", "boolean", "Figure marked * (preliminary) in the source"),
                    field("value", "number", "Count"),
                ], "primaryKey": ["release", "series_code", "year"]},
            },
        ],
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    u = unit_data()
    u.to_csv(OUT / "unit_data.csv", index=False)
    t = time_series()
    t.to_csv(OUT / "provincial_time_series.csv", index=False)
    json.dump(datapackage(len(u), len(t)), open(OUT / "datapackage.json", "w"), indent=2)
    print(f"unit_data: {len(u):,} rows, {u.muni_code.nunique()} municipalities, tables {u.table_id.nunique()}, "
          f"years {sorted(u.year.dropna().unique().tolist())}")
    print(f"provincial_time_series: {len(t):,} rows, {t.series_code.nunique()} series, years {t.year.min()}-{t.year.max()}")


if __name__ == "__main__":
    main()
