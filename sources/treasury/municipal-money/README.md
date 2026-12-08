# National Treasury: Municipal Money

API: https://municipaldata.treasury.gov.za/api/cubes (open, no key). Version folders are retrieval dates.

## 2026-12-08
- `audit_opinions_facts.json`, `audit_opinions_model.json`: `/audit_opinions/facts?pagesize=20000`. Auditor-General outcome for every municipality, FY-end 2009–2025.
- `municipalities.json`: `/municipalities/facts`. Demarcation code, district, province, category (A/B/C), MIIF class (A, B1 secondary city … B4 mostly rural).
- `delivery/*.csv`: `scripts/fetch_treasury_delivery.py`; one row per municipality × FY-end (× item / amount type).

| File | Cube | Cut | Years |
|---|---|---|---|
| `capital.csv` | `capital` | item 4100 (total), annual | 2009–2019 |
| `capital_v2.csv` | `capital_v2` | annual, by `capital_type` (NEW, RENEWAL, UPGRADING, REPAIR_MNT, DEPRECIATION) | 2018–2027 |
| `repmaint.csv` | `repmaint` | item 5005 (total repairs & maintenance) | 2009–2020 |
| `bsheet.csv` | `bsheet` | item 1300 (property, plant & equipment) | 2009–2019 |
| `fpos_v2.csv` | `financial_position_v2` | item 0230 (property, plant & equipment) | 2018–2027 |
| `creditors.csv` | `aged_creditor` | ACT, period 12 (June), all items; 0100 bulk electricity, 0200 bulk water, 1000 total | 2012–2019 |
| `creditors_v2.csv` | `aged_creditor_v2` | same | 2023–2026 |
| `uifwexp.csv` | `uifwexp` | unauthorised, irregular, fruitless & wasteful | 2012–2025 |

## Quirks
- Amount types kept: AUDA (audited actual), ADJB (adjusted budget). Zero amounts dropped, except in creditor files (a zero bulk amount with a non-zero total = reported, owes nothing).
- **Old vs mSCOA (`_v2`) cubes**: old run to FY2019-20, v2 from FY2017-18. On the 2018–19 overlap, levels agree (median ratio ≈ 1) but per-council capital spend only loosely (rank corr. 0.57).
- Old `capital` double-counts unless filtered to item 4100 (TOTAL). `capital_v2` items are leaf-level: sum NEW + RENEWAL + UPGRADING for capex.
- Aged creditors at period 12 are empty in v2 for FY2020–2022.
- Codes before FY2016-17 use 2011 municipal boundaries (234 local/metro councils), later ones 2016 boundaries (213).
- Spot check: Buffalo City FY2023-24 irregular expenditure R1 317 740 495 (matches municipalmoney.gov.za).
