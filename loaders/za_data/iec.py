"""Shared loader for IEC municipal election CSVs (2011 files are UTF-16)."""
import glob
from pathlib import Path
import pandas as pd

EVENTS = {2011: "197", 2016: "402", 2021: "1091", 2026: "1887"}
COLS = ["province", "municipality", "ward", "vd", "station", "registered",
        "ballot", "spoilt", "party", "votes", "generated"]


def _read(path):
    with open(path, "rb") as f:
        head = f.read(2)
    enc = "utf-16" if head in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    d = pd.read_csv(path, encoding=enc, dtype={"Ward": "string", "VotingDistrict": "string"},
                    usecols=lambda c: c != "VotingStationName")
    d.columns = [c for c in COLS if c != "station"]
    return d


def load_year(year: int, raw_iec: Path | None = None) -> pd.DataFrame:
    """Voting-district results for one LGE. Run scripts/fetch_iec.sh first."""
    from .paths import SOURCES
    raw_iec = Path(raw_iec) if raw_iec else SOURCES / "iec" / "lge"
    frames = [_read(f) for f in sorted(glob.glob(str(raw_iec / EVENTS[year] / "*.csv")))]
    d = pd.concat(frames, ignore_index=True).drop(columns=["generated"])
    d["year"] = year
    d["muni_code"] = d.municipality.str.split(" - ").str[0].str.strip()
    d["vd"] = d.vd.str.strip()
    d["ballot"] = d.ballot.replace({"DC 40%": "DC40"})
    return d
