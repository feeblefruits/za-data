"""Fetch delivery-capacity figures from National Treasury's Municipal Money API.

Writes one tidy CSV per query to sources/treasury/municipal-money/<today>/delivery/. Each row is
municipality x financial year (x item / amount type where relevant).

    .venv/bin/python scripts/fetch_treasury_delivery.py

Queries (see data/raw/README.md for what each measures):
  capital         old capital cube, item 4100 TOTAL, audited actual + adjusted budget, FY2009-10..2019-20
  capital_v2      mSCOA capital, by capital_type (NEW/RENEWAL/UPGRADING = capex, REPAIR_MNT = repairs), FY2017-18..
  repmaint        old repairs & maintenance, item 5005 total, audited actual
  bsheet          old balance sheet, item 1300 property, plant & equipment, audited actual
  fpos_v2         mSCOA financial position, item 0230 property, plant & equipment, audited actual
  creditors       old aged creditors, all items (0100 bulk electricity, 0200 bulk water used), June month-end actual
  creditors_v2    mSCOA aged creditors, same
  uifwexp         unauthorised, irregular, fruitless & wasteful expenditure (audited notes)
"""
from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://municipaldata.treasury.gov.za/api/cubes"
import datetime
OUT = Path(__file__).resolve().parent.parent / "sources" / "treasury" / "municipal-money" / datetime.date.today().isoformat() / "delivery"

QUERIES = {
    "capital": ("capital", 'item.code:"4100"|period_length.length:"year"', "demarcation.code|financial_year_end.year|amount_type.code", "total_assets.sum"),
    "capital_v2": ("capital_v2", 'period_length.length:"year"', "demarcation.code|financial_year_end.year|amount_type.code|capital_type.code", "amount.sum"),
    "repmaint": ("repmaint", 'item.code:"5005"|period_length.length:"year"', "demarcation.code|financial_year_end.year|amount_type.code", "amount.sum"),
    "bsheet": ("bsheet", 'item.code:"1300"|period_length.length:"year"', "demarcation.code|financial_year_end.year|amount_type.code", "amount.sum"),
    "fpos_v2": ("financial_position_v2", 'item.code:"0230"|period_length.length:"year"', "demarcation.code|financial_year_end.year|amount_type.code", "amount.sum"),
    "creditors": ("aged_creditor", 'amount_type.code:"ACT"|financial_period.period:12', "demarcation.code|financial_year_end.year|item.code", "total_amount.sum"),
    "creditors_v2": ("aged_creditor_v2", 'amount_type.code:"ACT"|financial_period.period:12', "demarcation.code|financial_year_end.year|item.code", "total_amount.sum"),
    "uifwexp": ("uifwexp", "", "demarcation.code|financial_year_end.year|item.code", "amount.sum"),
}
KEEP_AMOUNT_TYPES = {"AUDA", "ADJB"}
BULK_CREDITOR_ITEMS = {"0100", "0200"}  # bulk electricity, bulk water


def get(url: str) -> dict:
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return json.load(r)
        except Exception as e:  # network hiccup: back off and retry
            if attempt == 4:
                raise
            print(f"  retry {attempt + 1}: {e}")
            time.sleep(2 ** attempt * 2)


def fetch(name: str, cube: str, cut: str, drill: str, agg: str) -> list[dict]:
    rows, page = [], 1
    while True:
        params = {"drilldown": drill, "aggregates": agg, "pagesize": 10000, "page": page}
        if cut:
            params["cut"] = cut
        d = get(f"{API}/{cube}/aggregate?" + urllib.parse.urlencode(params, safe='|:"'))
        cells = d.get("cells", [])
        rows += cells
        if len(cells) < 10000:
            break
        page += 1
    print(f"{name:13} {len(rows):6} cells (total_cell_count {d.get('total_cell_count')})")
    return rows


def main(only: list[str] | None = None):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (cube, cut, drill, agg) in QUERIES.items():
        if only and name not in only:
            continue
        rows = fetch(name, cube, cut, drill, agg)
        if "amount_type.code" in drill:
            rows = [r for r in rows if r["amount_type.code"] in KEEP_AMOUNT_TYPES]
        if name.startswith("creditors"):
            # keep every item so a council that reported but owes nothing for bulk services
            # (all items present, 0100/0200 zero) can be told apart from one that did not report
            rows = [r for r in rows if r.get(agg) is not None]
        else:
            rows = [r for r in rows if r.get(agg) not in (None, 0, 0.0)]
        cols = list(rows[0].keys())
        with open(OUT / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        years = sorted({r["financial_year_end.year"] for r in rows})
        print(f"  kept {len(rows)} rows, years {years[0]}–{years[-1]}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
