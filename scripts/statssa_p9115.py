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

import difflib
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
PROVINCE_ALIASES = {k.lower(): k for k in PROVINCES} | {
    "kwazulu natal": "KwaZulu-Natal", "kwazulu-natal": "KwaZulu-Natal", "north-west": "North West",
    "northern province": "Limpopo", "limpopo province": "Limpopo",
}
YEAR = re.compile(r"^(20\d\d)(\.0)?(\*?)$")


def norm(name: str) -> str:
    """Comparable municipality name: lower case, no type suffix, no punctuation."""
    n = str(name).lower()
    n = re.sub(r"\b(local|metropolitan|district) municipality\b", "", n)
    n = re.sub(r"\bmunicipality\b", "", n)
    n = re.sub(r"\s+(dm|lm)\s*$", "", n)
    n = n.replace("metroplitan", "")  # a Stats SA typo for Buffalo City
    n = re.sub(r"\b(munisipaliteit|municpality|muncipality|municipalitymunicipality|distirct|distict|distrct)\b", "", n)
    n = re.sub(r"local(?= |$)|district(?= |$)", "", n)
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


def treasury_codes() -> pd.DataFrame:
    """Every council Treasury knows, with the financial years it has audit records for.

    The audit years tell which boundary set a code belongs to, so names can be matched only against
    councils that existed in the year a figure refers to (2006, 2011 and 2016 boundaries differ).
    """
    tdir = sorted((ROOT / "sources" / "treasury" / "municipal-money").glob("*/municipalities.json"))[-1].parent
    d = pd.json_normalize(json.load(open(tdir / "municipalities.json"))["data"])
    d = d.rename(columns={"municipality.demarcation_code": "code", "municipality.name": "name",
                          "municipality.province_code": "prov"})[["code", "name", "prov"]]
    d["prov"] = d.prov.replace({"KZ": "KZN", "LP": "LIM", "GP": "GT"})
    d["key"] = d.name.str.replace(r"\s*\((NC|MP|NW|FS|EC|KZN|GT|WC|LIM)\)$", "", regex=True).map(norm)
    a = pd.json_normalize(json.load(open(tdir / "audit_opinions_facts.json"))["data"])
    a.columns = ["code", "label", "fy", "op_code", "opinion", "url"]
    span = a.groupby("code").fy.agg(fy_first="min", fy_last="max")
    return d.merge(span, left_on="code", right_index=True, how="left")


FUZZY: list = []  # (province, name, year, code) matched by similarity, written to the coverage report


def match_codes(d: pd.DataFrame) -> pd.Series:
    """Demarcation code for each (province_code, municipality, year) row of d."""
    tc = treasury_codes()
    out = {}
    for (pc, name, year), _ in d.groupby(["province_code", "municipality", "year"]).groups.items():
        k = norm(name)
        y = max(int(year), 2010)  # audits start FY2009-10: earlier years use the councils alive then
        cand = tc[(tc.prov == pc) & (tc.key == k)]
        alive = cand[(cand.fy_first.fillna(0) <= y + 1) & (cand.fy_last.fillna(9999) >= y)]
        pick = alive if len(alive) else cand
        code = pick.code.iloc[0] if len(pick) == 1 else MANUAL.get(k)
        if code is None and len(pick) > 1:  # several councils of that name: take the one alive in that year
            code = pick.sort_values("fy_last").code.iloc[-1]
        if code is None:  # typos: closest name in the same province among councils alive then (strict cutoff)
            pool = tc[(tc.prov == pc) & (tc.fy_first.fillna(0) <= y + 1) & (tc.fy_last.fillna(9999) >= y)]
            near = difflib.get_close_matches(k, pool.key.tolist(), n=1, cutoff=0.88)
            if near:
                code = pool[pool.key == near[0]].code.iloc[0]
                FUZZY.append((pc, name, int(year), code))
        out[(pc, name, year)] = code
    return pd.Series([out[(p, n, y)] for p, n, y in zip(d.province_code, d.municipality, d.year)], index=d.index)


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
    # earlier names of councils that kept their code (Treasury lists the current name only)
    "hibiscuscoast": "KZN216", "ezinqoleni": "KZN215", "thebigfivefalsebay": "KZN273", "uthungulu": "DC28",
    "greatersekhukhune": "DC47", "makhudutamaga": "LIM473", "eden": "DC4", "tlokwe": "NW402", "cacadu": "DC10",
    "saartjiebaartman": "DC10", "lukhanji": "EC134", "camdeboo": "EC101", "engcobo": "EC137",
    "buffalocity": "BUF",
}


NUMBER_HEADERS = {"nr.", "no.", "nr", "no"}
TABLE_KEYS = [  # (key, test on the lower-case table title)
    ("free_basic", lambda t: "free basic" in t and "consumer units" in t and "receiv" in t),
    ("services", lambda t: "consumer units" in t and "receiv" in t and ("selected" in t or "services from" in t)),
    ("water_access", lambda t: "water supply" in t),
    ("toilets", lambda t: "toilet" in t),
    ("indigent", lambda t: "indigent" in t and "benefit" in t),
]


def table_key(title: str) -> str | None:
    t = " ".join(str(title).lower().split())
    for key, test in TABLE_KEYS:
        if test(t):
            return key
    return None


def _is_number(v) -> bool:
    """A row number such as 1 or '12' (empty cells are not: float('nan') parses)."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return False
    return bool(re.fullmatch(r"\d+(\.0)?", str(v).strip()))


def _header_columns(header: pd.DataFrame, first_value_col: int) -> dict:
    header = header.copy()
    header.iloc[:, first_value_col:] = header.iloc[:, first_value_col:].T.ffill().T  # merged cells
    cols = {}
    for c in range(first_value_col, header.shape[1]):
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
    return cols


def parse_sheet(path: Path, sheet: str) -> pd.DataFrame:
    """One block per province. Two layouts:
    A (2023 edition): 'Province/district/local municipality' header; district in col 0, council in col 1.
    B (2006-2022 editions): 'Nr.'/'No.' header with the province name beside it; row number in col 0,
       council name in col 1 ('Municipality Name').
    """
    d = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    d = d.loc[:, d.notna().sum() >= 3]  # some sheets are 16 384 columns wide, with stray cells at the edge
    if d.shape[1] < 3:
        return pd.DataFrame()
    d.columns = range(d.shape[1])
    title = " ".join(str(d.iloc[0, 0]).split())
    rows, province, i, label_row = [], None, 0, -1
    while i < len(d):
        c0, c1 = d.iloc[i, 0], d.iloc[i, 1]
        s0 = " ".join(str(c0).split()) if pd.notna(c0) else ""
        s1 = " ".join(str(c1).split()) if pd.notna(c1) else ""
        if PROVINCE_ALIASES.get(s0.lower()) and d.iloc[i, 1:].isna().all():
            province = PROVINCE_ALIASES[s0.lower()]
        elif not s0 and PROVINCE_ALIASES.get(s1.lower()):
            province = PROVINCE_ALIASES[s1.lower()]  # province on its own row in column 1 (2020-2022)
            label_row = i                            # may also carry a department label (Table 2.2)
        layout = "A" if (s0.startswith("Province/") or s0 == "District") else "B" if s0.lower() in NUMBER_HEADERS else None
        if layout is None:
            i += 1
            continue
        h = i
        h0 = label_row if label_row == i - 1 else h  # include the province/department row in the header
        if layout == "B" and PROVINCE_ALIASES.get(s1.lower()):
            province = PROVINCE_ALIASES[s1.lower()]
        j = h + 1
        if layout == "A":
            while j < len(d) and pd.isna(d.iloc[j, 1]):
                j += 1
        else:
            while j < len(d) and not _is_number(d.iloc[j, 0]):
                j += 1
        cols = _header_columns(d.iloc[h0:j], 2)
        district, k = None, j
        while k < len(d):
            a, b = d.iloc[k, 0], d.iloc[k, 1]
            sa = " ".join(str(a).split()) if pd.notna(a) else ""
            sb = " ".join(str(b).split()) if pd.notna(b) else ""
            if sa.lower().startswith("total") or sb.lower().startswith("total"):
                break
            if layout == "A":
                if sa and not sb:
                    break
                if sa:
                    district = sa
            elif not _is_number(a):
                break
            if sb:
                for c, (label, year, revised) in cols.items():
                    rows.append({"province": province, "district_area": district if layout == "A" else None,
                                 "municipality": sb, "indicator": label, "year": year, "revised": revised,
                                 "value_raw": d.iloc[k, c]})
            k += 1
        i = k + 1
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out.insert(0, "table_key", table_key(title))
    out.insert(0, "table_title", title)
    out.insert(0, "table_id", sheet.strip())
    out["value"] = pd.to_numeric(out.value_raw, errors="coerce")
    return out


def unit_files() -> list[Path]:
    files = [p for p in SRC.rglob("*") if p.suffix.lower() in (".xls", ".xlsx") and "time series" not in p.name.lower()]
    return sorted(files)


def unit_data() -> pd.DataFrame:
    frames = []
    for path in unit_files():
        rel = path.relative_to(SRC).parts
        release, variant = int(rel[0]), (rel[1] if len(rel) > 2 else "")
        for sheet in pd.ExcelFile(path).sheet_names:
            t = parse_sheet(path, sheet)
            if len(t):
                t.insert(0, "release", release)
                t.insert(1, "release_variant", variant)
                t.insert(2, "source_file", path.relative_to(ROOT).as_posix())
                frames.append(t)
        print(f"  parsed {path.relative_to(SRC)}")
    d = pd.concat(frames, ignore_index=True)
    # a few department tables lose their province heading: take it from the same council elsewhere in the file
    known = d.dropna(subset=["province"]).drop_duplicates(["source_file", "municipality"]).set_index(
        ["source_file", "municipality"]).province
    fill = pd.Series(list(zip(d.source_file, d.municipality)), index=d.index).map(known)
    d["province"] = d.province.fillna(fill)
    # a few sheets miss a province heading and carry the previous province on: use the council's
    # province in most tables of the same workbook
    # (names shared by two provinces, e.g. Emalahleni EC/MP or Naledi FS/NW, keep both: only a province
    # that a name carries in under 15% of its rows in the file is treated as a mis-heading)
    cnt = d.groupby(["source_file", "municipality", "province"]).size().rename("n").reset_index()
    cnt["share"] = cnt.n / cnt.groupby(["source_file", "municipality"]).n.transform("sum")
    top = cnt.sort_values("n").drop_duplicates(["source_file", "municipality"], keep="last").set_index(
        ["source_file", "municipality"]).province
    share = cnt.set_index(["source_file", "municipality", "province"]).share
    key3 = pd.Series(list(zip(d.source_file, d.municipality, d.province)), index=d.index)
    outlier = key3.map(share).fillna(0) < 0.15
    d.loc[outlier, "province"] = pd.Series(list(zip(d.source_file, d.municipality)), index=d.index)[outlier].map(top)
    d["release_variant"] = d.release_variant.fillna("")
    d["year_from_release"] = d.year.isna()  # e.g. a table with no year heading: it is the release year
    d["year"] = d.year.fillna(d.release).astype(int)
    d["province_code"] = d.province.map(PROVINCES)
    d["muni_type"] = d.municipality.map(muni_type)
    # boundaries change at local elections (May 2011, Aug 2016); a year ending 30 June keeps the boundaries in force
    # for most of it, and Stats SA lists the old councils through the year to June 2011 and June 2016
    d["boundary_vintage"] = pd.cut(d.year, [0, 2011, 2016, 9999], labels=[2006, 2011, 2016]).astype(int)
    d["muni_code"] = match_codes(d)
    OUT.mkdir(parents=True, exist_ok=True)
    miss = (d.loc[d.muni_code.isna()].groupby(["boundary_vintage", "province_code", "municipality"])
            .agg(rows=("value", "size"), years=("year", lambda x: f"{x.min()}-{x.max()}")).reset_index())
    miss.to_csv(OUT / "unmatched_names.csv", index=False)
    pd.DataFrame(FUZZY, columns=["province_code", "municipality", "year", "muni_code"]).drop_duplicates(
        ["province_code", "municipality", "muni_code"]).to_csv(OUT / "fuzzy_matches.csv", index=False)
    print("unmatched names by boundary vintage:", miss.groupby("boundary_vintage").size().to_dict(),
          "| rows:", miss.groupby("boundary_vintage").rows.sum().to_dict())
    print(miss[miss.boundary_vintage >= 2011].to_string(index=False))
    text = d.value.isna() & d.value_raw.notna()
    if text.any():
        print("non-numeric cells:", d.loc[text, "value_raw"].astype(str).value_counts().head(10).to_dict())
    cols = ["release", "release_variant", "source_file", "table_id", "table_title", "table_key", "province",
            "province_code", "district_area", "municipality", "muni_code", "muni_type", "boundary_vintage",
            "indicator", "year", "year_from_release", "revised", "value"]
    return d[cols]


def time_series() -> pd.DataFrame:
    frames = []
    for path in sorted(p for p in SRC.glob("*/*.xlsx") if "time series" in p.name.lower()):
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


TABLE_COLS = ["table_uid", "release", "release_variant", "source_file", "table_id", "table_title", "table_key"]
UNIT_COLS = ["table_uid", "table_key", "province_code", "district_area", "municipality", "muni_code", "muni_type",
             "boundary_vintage", "indicator", "year", "year_from_release", "revised", "value"]


def datapackage(unit_files: dict[str, int], n_tables: int, ts_rows: int) -> dict:
    unit_schema = {"fields": [
        field("table_uid", "string", "Key into tables.csv (release, file and sheet)"),
        field("table_key", "string", "Core tables across editions: services, free_basic, water_access, toilets, indigent; empty for others"),
        field("province_code", "string", "WC EC NC FS KZN NW GT MP LIM"),
        field("district_area", "string", "District or metro area (2023 edition only)"),
        field("municipality", "string", "Council name as written by Stats SA"),
        field("muni_code", "string", "Municipal Demarcation Board code (e.g. CPT, WC014, DC1), matched by name; empty if unmatched"),
        field("muni_type", "string", "local, district or metro", enum=["local", "district", "metro"]),
        field("boundary_vintage", "integer", "Demarcation the figure refers to: 2006 (data years to 2011), 2011 (2012-2016), 2016 (2017 on)"),
        field("indicator", "string", "Column headings joined with ' | ', e.g. 'Water' or 'Full-time | Male'"),
        field("year", "integer", "Year ending 30 June"),
        field("year_from_release", "boolean", "The table has no year heading; year set to the release year"),
        field("revised", "boolean", "Figure marked * in the source (revised in this edition, or preliminary in the next)"),
        field("value", "number", "Count (consumer units, households, posts or municipalities); empty where the source shows '.', '~' or '-'"),
    ]}
    resources = [{
        "name": "tables", "path": "tables.csv", "format": "csv", "mediatype": "text/csv",
        "description": f"One row per sheet of every unit-data workbook ({n_tables} sheets).",
        "schema": {"fields": [
            field("table_uid", "string", "release[-variant]/sheet"),
            field("release", "integer", "Edition: data year of the P9115 release (year ending 30 June)"),
            field("release_variant", "string", "Empty for the main workbook; 'revised-single-year' for the extra 2016 file"),
            field("source_file", "string", "Raw file in this repository"),
            field("table_id", "string", "Sheet name; numbering changes between editions"),
            field("table_title", "string", "Full table title"),
            field("table_key", "string", "Stable key for core tables (see unit-data resources)"),
        ], "primaryKey": ["table_uid"]},
    }]
    for path, n in sorted(unit_files.items()):
        resources.append({
            "name": "unit_" + Path(path).name.split(".")[0].replace("p9115_unit_", "").replace("-", "_"),
            "path": path, "format": "csv", "compression": "gz", "mediatype": "text/csv",
            "description": f"Municipality-level figures from one edition, {n:,} rows: one per council x sheet x indicator x year.",
            "schema": unit_schema,
        })
    resources.append({
        "name": "provincial_time_series", "path": "provincial_time_series.csv", "format": "csv", "mediatype": "text/csv",
        "description": f"Province and national series from each time-series workbook (2020-2023 editions), {ts_rows:,} rows.",
        "schema": {"fields": [
            field("release", "integer", "Edition the series comes from"),
            field("source_file", "string", "Raw file in this repository"),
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
    })
    return {
        "name": "statssa-p9115",
        "title": "Stats SA P9115: Non-financial census of municipalities (tidy)",
        "description": "Annual census of every municipality, years ending 30 June 2005-2023: consumer units served "
                       "with water, electricity, sanitation and refuse; free basic services; indigent households; "
                       "staffing. Converted from the Stats SA unit-data and time-series workbooks by "
                       "scripts/statssa_p9115.py. Each edition revises the previous year: prefer the latest edition.",
        "homepage": "https://www.statssa.gov.za/?page_id=1854&PPN=P9115",
        "licenses": [{"name": "Stats SA terms of use", "path": "https://www.statssa.gov.za/?page_id=425"}],
        "sources": [{"title": "Statistics South Africa", "path": "https://www.statssa.gov.za"}],
        "resources": resources,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    u = unit_data()
    u["table_uid"] = (u.release.astype(str) + u.release_variant.map(lambda v: f"-{v}" if v else "")
                      + "/" + u.table_id)
    tables = u.drop_duplicates("table_uid")[TABLE_COLS].sort_values("table_uid")
    tables.to_csv(OUT / "tables.csv", index=False)
    (OUT / "unit_data.csv").unlink(missing_ok=True)
    (OUT / "unit").mkdir(exist_ok=True)
    for old in (OUT / "unit").glob("*.csv.gz"):
        old.unlink()
    files = {}
    for (rel, var), g in u.groupby(["release", "release_variant"]):
        name = f"unit/p9115_unit_{rel}{'-' + var if var else ''}.csv.gz"
        g[UNIT_COLS].to_csv(OUT / name, index=False, compression={"method": "gzip", "mtime": 0})
        files[name] = len(g)
    t = time_series()
    t.to_csv(OUT / "provincial_time_series.csv", index=False)
    json.dump(datapackage(files, len(tables), len(t)), open(OUT / "datapackage.json", "w"), indent=2)
    cov = (u[u.table_key == "services"].dropna(subset=["muni_code"])
           .groupby(["release", "year"]).muni_code.nunique().unstack("year"))
    print("councils with a 'services' figure, edition x year:")
    print(cov.fillna(0).astype(int).to_string())
    print(f"unit data: {len(u):,} rows in {len(files)} files, {u.muni_code.nunique()} council codes, "
          f"{len(tables)} sheets; provincial_time_series: {len(t):,} rows")


if __name__ == "__main__":
    main()
