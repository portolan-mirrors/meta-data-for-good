"""Pick one conversion batch per CHMv2 tile from tools/convert_dates.py output.

convert_dates.py writes batches in pairs, PARTS/rows-<tag>.parquet and
PARTS/summary-<tag>.parquet, and never deletes one. A resumed run, or a run
after the publisher changed a file, can leave the same tile in several
batches. The active batch of a tile is the newest one (by file time) whose
summary carries the tile's current ETag; rows of the other batches are
ignored. Without a listing, the newest batch wins.
"""
from __future__ import annotations

from pathlib import Path

import pyarrow.parquet as pq


def tag_of(path: Path) -> str:
    return path.name.split("-", 1)[1].removesuffix(".parquet")


def active(parts: Path, etags: dict[str, str] | None = None) -> tuple[dict[str, str], dict]:
    """(tile -> active batch tag, tile -> its summary row)."""
    files = sorted(parts.glob("summary-*.parquet"), key=lambda f: (f.stat().st_mtime, f.name))
    tags: dict[str, str] = {}
    rows: dict[str, dict] = {}
    for f in files:
        tag = tag_of(f)
        for r in pq.read_table(f).to_pylist():
            if etags is not None and etags.get(r["tile"]) != r["etag"]:
                continue
            tags[r["tile"]] = tag
            rows[r["tile"]] = r
    return tags, rows


def listing_etags(listing_tsv: Path, prefix: str) -> dict[str, str]:
    """tile -> ETag of each observation-date GeoJSON in a tools/list_upstream.py listing."""
    out = {}
    for line in listing_tsv.read_text().splitlines():
        k, _size, etag, _lm = line.split("\t")
        if k.startswith(prefix) and k.endswith(".geojson"):
            out[k[len(prefix):-len(".geojson")]] = etag
    return out
