"""National Treasury Municipal Money data."""
import json
import pandas as pd
from .paths import latest



def _dir(version=None):
    return latest("treasury", "municipal-money") if version is None else latest("treasury", "municipal-money").parent / version


def audit_opinions(version=None) -> pd.DataFrame:
    """One row per municipality x financial-year end: opinion text and a 0-4 score (clean = 4, disclaimer = 0)."""
    d = pd.json_normalize(json.load(open(_dir(version) / "audit_opinions_facts.json"))["data"])
    d.columns = ["muni_code", "label", "fy", "op_code", "opinion", "report_url"]

    def score(op):
        o = op.lower()
        if "outstanding" in o:
            return None            # not yet audited: missing, not a fail
        if "no findings" in o:
            return 4.0             # clean audit
        for prefix, s in (("unqualified", 3.0), ("qualified", 2.0), ("adverse", 1.0), ("disclaimer", 0.0)):
            if o.startswith(prefix):
                return s
        return None

    d["score"] = d.opinion.map(score).astype(float)
    return d


def municipalities(version=None) -> pd.DataFrame:
    d = pd.json_normalize(json.load(open(_dir(version) / "municipalities.json"))["data"])
    d.columns = [c.replace("municipality.", "") for c in d.columns]
    return d


def delivery(name: str, version=None) -> pd.DataFrame:
    """A delivery-capacity series (capital, capital_v2, repmaint, bsheet, fpos_v2, creditors, creditors_v2, uifwexp)."""
    d = pd.read_csv(_dir(version) / "delivery" / f"{name}.csv", dtype={"item.code": str})
    d = d.rename(columns={"demarcation.code": "muni_code", "financial_year_end.year": "fy",
                          "amount_type.code": "amount_type", "item.code": "item", "capital_type.code": "capital_type"})
    val = [c for c in d.columns if c.endswith(".sum")][0]
    return d.rename(columns={val: "amount"})
