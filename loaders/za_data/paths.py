"""Locate the library root (env ZA_DATA overrides) and the latest version folder of a dataset."""
import os
from pathlib import Path

ROOT = Path(os.environ.get("ZA_DATA", Path(__file__).resolve().parents[2]))
SOURCES = ROOT / "sources"


def latest(publisher: str, dataset: str) -> Path:
    """Most recent version folder (folders sort by date or year)."""
    d = SOURCES / publisher / dataset
    versions = sorted(p for p in d.iterdir() if p.is_dir())
    if not versions:
        raise FileNotFoundError(f"no versions under {d}")
    return versions[-1]
