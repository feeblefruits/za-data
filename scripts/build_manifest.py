"""Rebuild manifest.csv from sources/. Keeps url/licence/notes already recorded for a path."""
import csv, hashlib, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAN = ROOT / "manifest.csv"
FIELDS = ["path", "publisher", "dataset", "version", "url", "retrieved", "sha256", "bytes", "licence", "notes"]
SKIP = {"README.md"}
IGNORED = ("sources/iec/lge/",)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    old = {}
    if MAN.exists():
        old = {r["path"]: r for r in csv.DictReader(open(MAN))}
    rows = []
    for p in sorted((ROOT / "sources").rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if not p.is_file() or p.name in SKIP or rel.startswith(IGNORED):
            continue
        parts = rel.split("/")
        r = old.get(rel, {})
        rows.append({
            "path": rel, "publisher": parts[1], "dataset": parts[2], "version": parts[3] if len(parts) > 4 else "",
            "url": r.get("url", ""), "retrieved": r.get("retrieved", datetime.date.today().isoformat()),
            "sha256": sha(p), "bytes": p.stat().st_size, "licence": r.get("licence", ""), "notes": r.get("notes", ""),
        })
    with open(MAN, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} files in manifest.csv")


if __name__ == "__main__":
    main()
