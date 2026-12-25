#!/usr/bin/env python3
"""Every collection with items has a STAC-GeoParquet index (brief item 13).

A tiled collection's index is Hive-partitioned: the collection must carry a
`partition:glob` ending in items.parquet, and each partition item a `data`
asset at ../index/<key>=<value>/items.parquet. A collection whose items are
JSON documents (grid-rasters) must carry an `items.parquet` asset. A
single-file collection (no item links) is exempt. With MDFG_QUERY_LOCAL=1
the test also opens each staged index file, checks the STAC-GeoParquet
columns, and checks that the collection's table:columns name exactly the
file's columns.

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

errors: list[str] = []
checked = exempt = opened = 0
for path in sorted(BASE.rglob("collection.json")):
    coll = json.loads(path.read_text())
    rel = path.parent.relative_to(BASE).as_posix()
    items = [link for link in coll["links"] if link["rel"] == "item"]
    if not items:
        exempt += 1
        # A single-file table still has its documented columns checked.
        if os.environ.get("MDFG_QUERY_LOCAL") == "1" and coll.get("table:columns"):
            import pyarrow.parquet as pq
            for a in coll["assets"].values():
                if a["href"].endswith(".parquet") and "data" in a.get("roles", []):
                    names = set(pq.read_schema(DATA / rel / a["href"]).names)
                    documented = {c["name"] for c in coll["table:columns"]}
                    if names != documented:
                        errors.append(f"{rel}/{a['href']}: table:columns differ from the file: "
                                      f"{sorted(documented ^ names)}")
                    opened += 1
        continue
    checked += 1
    files = []
    if "partition:glob" in coll:
        if not coll.get("table:columns"):
            errors.append(f"{rel}: a partitioned index with no table:columns")
        if not coll["partition:glob"].endswith("/items.parquet"):
            errors.append(f"{rel}: partition:glob does not end in items.parquet")
        for link in items:
            item = json.loads((path.parent / link["href"]).read_text())
            href = item["assets"].get("data", {}).get("href", "")
            if not (href.startswith("../index/") and href.endswith("/items.parquet")):
                errors.append(f"{rel}/{link['href']}: no data asset at ../index/*/items.parquet")
            files.append(f"{rel}/{item['id']}/{href}")
    else:
        idx = [a for a in coll["assets"].values() if a["href"].endswith("items.parquet")]
        if not idx:
            errors.append(f"{rel}: has items but no items.parquet asset")
        files += [f"{rel}/{a['href']}" for a in idx]
    if os.environ.get("MDFG_QUERY_LOCAL") == "1":
        import pyarrow.parquet as pq
        for f in files:
            local = (DATA / f).resolve()
            if not local.exists():
                errors.append(f"{f}: not staged in {DATA}")
                continue
            names = set(pq.read_schema(local).names)
            missing = REQUIRED - names
            if missing:
                errors.append(f"{f}: missing STAC-GeoParquet columns {sorted(missing)}")
            # The documented columns must be the file's columns, no more and no fewer.
            documented = {c["name"] for c in coll.get("table:columns", [])}
            if documented and documented != names:
                errors.append(f"{f}: table:columns differ from the file: documented only "
                              f"{sorted(documented - names)}, in the file only "
                              f"{sorted(names - documented)}")
            opened += 1

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: {checked} collections with items have an items.parquet index, {exempt} "
      f"single-file collections exempt, {opened} index files opened")
