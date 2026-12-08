# za-data: reusable South African public data

Raw source files, their provenance, and small loaders, so any project can start from the same
checked inputs instead of downloading and cleaning again.

## Layout
```
manifest.csv                      one row per file: path, publisher, dataset, version, url, retrieved, sha256, bytes, licence, notes
sources/<publisher>/<dataset>/<version>/   raw files, never edited
sources/<publisher>/<dataset>/README.md    provenance, quirks, boundary vintage, known gaps
loaders/za_data/                  Python loaders returning tidy pandas frames
derived/<publisher>/<dataset>/     tidy CSV + Frictionless datapackage.json, rebuilt by a script from sources/
scripts/                          fetchers for sources that allow automated download; converters; build_manifest.py
```
Raw files stay untouched in `sources/`; anything cleaned lives in `derived/` with a `datapackage.json`
(https://specs.frictionlessdata.io/data-package/) giving each column's type and meaning.

## What's here
| Publisher | Dataset | Level | Years | How it gets here |
|---|---|---|---|---|
| National Treasury | Municipal Money: audit opinions, municipalities, delivery-capacity cubes | municipality | FY2009–2027 | `scripts/fetch_treasury_delivery.py` (API) |
| IEC | Local government election results | voting district | 2011, 2016, 2021, 2026 | `scripts/fetch_iec.sh` (~800 MB, git-ignored) |
| DWS | Green Drop 2025, Annexure A (via PMG) | water services authority | 2025 | `scripts/extract_green_drop.py` |
| Stats SA | P9115 Non-financial census of municipalities | municipality (2022–23), province (2006–23) | 2006–2023 | manual download; tidy CSV via `scripts/statssa_p9115.py` |
| Stats SA | Household services: Census 2011, CS 2016, Census 2022 | local municipality (2016 boundaries) | 2011, 2016, 2022 | manual SuperWEB export |

## Use from a project
```bash
git clone https://github.com/feeblefruits/za-data ../za-data        # or add as a submodule
pip install -e ../za-data/loaders                                    # pandas, pyarrow
```
```python
from za_data import treasury, iec, statssa, paths
ops = treasury.audit_opinions()          # muni_code, fy, opinion, score
deliv = treasury.delivery("uifwexp")     # tidy delivery-capacity series
svc = statssa.p9115_services()           # consumer units served, per council per year
```
Pin the commit you used in your project's README so results stay reproducible.

## Adding a source
1. Put the untouched files in `sources/<publisher>/<dataset>/<version>/` (version = release year or retrieval date).
2. Write or extend that dataset's `README.md`: URL, retrieval date, what each file holds, licence/terms, quirks.
3. Run `python scripts/build_manifest.py` and commit the files with the updated `manifest.csv`.

## Terms
All sources are public South African government data. Stats SA, Treasury, IEC and DWS material is
reproduced for research with attribution; check each publisher's terms before redistributing outside this private repo.
