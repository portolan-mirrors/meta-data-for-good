#!/usr/bin/env python3
"""Every collection with items has a STAC-GeoParquet index (brief item 13).

A tiled collection's index is Hive-partitioned: the collection must carry a
`partition:glob` ending in items.parquet and a `table:columns` list, and
each partition item a `data` asset at ../index/<key>=<value>/items.parquet.
A collection whose items are JSON documents (the grid collections) must
carry an `items.parquet` asset. A collection with no items is exempt.

With MDFG_QUERY_LOCAL=1 the test also opens the staged files: each index
file must have the STAC-GeoParquet columns, a partitioned index's columns
must be exactly its `table:columns`, and so must a collection-level data
GeoParquet's.

Run: python3 tests/test_items_parquet.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from publish import load_config  # noqa: E402

config = load_config()
BASE = ROOT / config["publish_dir"]
DATA = (ROOT / config["data_dir"]).resolve()
REQUIRED = {"stac_version", "assets", "bbox", "geometry", "id", "type"}
LOCAL = os.environ.get("MDFG_QUERY_LOCAL") == "1"

errors: list[str] = []
checked = exempt = opened = 0


def columns(rel: str) -> set[str] | None:
    """The column names of a staged Parquet file, or None (with an error) if absent."""
    global opened
    import pyarrow.parquet as pq
    local = (DATA / rel).resolve()
    if not local.exists():
        errors.append(f"{rel}: not staged in {DATA}")
        return None
    opened += 1
    return set(pq.read_schema(local).names)


def same(rel: str, names: set[str], documented: set[str]) -> None:
    if names != documented:
        errors.append(f"{rel}: table:columns differ from the file: documented only "
                      f"{sorted(documented - names)}, in the file only "
                      f"{sorted(names - documented)}")


for path in sorted(BASE.rglob("collection.json")):
    coll = json.loads(path.read_text())
    rel = path.parent.relative_to(BASE).as_posix()
    items = [link for link in coll["links"] if link["rel"] == "item"]
    documented = {c["name"] for c in coll.get("table:columns", [])}
    partitioned = "partition:glob" in coll
    # A collection-level GeoParquet table documented by table:columns.
    if LOCAL and documented and not partitioned:
        for a in coll["assets"].values():
            if a["href"].endswith(".parquet") and "data" in a.get("roles", []):
                names = columns(f"{rel}/{a['href']}")
                if names is not None:
                    same(f"{rel}/{a['href']}", names, documented)
    if not items:
        exempt += 1
        continue
    checked += 1
    index_files = []
    if partitioned:
        if not documented:
            errors.append(f"{rel}: a partitioned index with no table:columns")
        if not coll["partition:glob"].endswith("/items.parquet"):
            errors.append(f"{rel}: partition:glob does not end in items.parquet")
        for link in items:
            item = json.loads((path.parent / link["href"]).read_text())
            href = item["assets"].get("data", {}).get("href", "")
            if not (href.startswith("../index/") and href.endswith("/items.parquet")):
                errors.append(f"{rel}/{link['href']}: no data asset at ../index/*/items.parquet")
                continue
            index_files.append(str(Path(rel) / item["id"] / href))
    else:
        idx = [a for a in coll["assets"].values() if a["href"].endswith("items.parquet")]
        if not idx:
            errors.append(f"{rel}: has items but no items.parquet asset")
        index_files += [f"{rel}/{a['href']}" for a in idx]
    if LOCAL:
        for f in index_files:
            f = os.path.normpath(f)
            names = columns(f)
            if names is None:
                continue
            missing = REQUIRED - names
            if missing:
                errors.append(f"{f}: missing STAC-GeoParquet columns {sorted(missing)}")
            if partitioned:
                same(f, names, documented)

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: {checked} collections with items have an items.parquet index, {exempt} "
      f"without items exempt, {opened} staged files opened")
