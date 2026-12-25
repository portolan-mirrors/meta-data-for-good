#!/usr/bin/env python3
"""Merge converted CHMv2 observation-date rows into one GeoParquet per partition.

Reads the row batches of tools/convert_dates.py (PARTS/rows-*.parquet) and
writes OUT/canopy-height/chm-v2/dates/qk=<NN>/acquisition-dates.parquet, one
row per observation-date polygon: `tile`, `acq_date` and `geometry`, plus a
`bbox` covering column, Hilbert-sorted, GeoParquet 1.1, zstd. The partition
key is the first two digits of the tile's quadkey, as in the item index.

With --base, the rows of the tiles in --replace are dropped from the
published partition BASE and the new rows are added: the sync rebuilds a
partition from the tiles that changed and keeps the rest unchanged.

    python tools/build_dates.py PARTS OUT [--only NN ...]
    python tools/build_dates.py PARTS OUT --only NN --base FILE --replace TILES.txt
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

GEO = {"version": "1.1.0", "primary_column": "geometry",
       "columns": {"geometry": {"encoding": "WKB",
                                "geometry_types": ["Polygon", "MultiPolygon"]}}}
COLS = ["tile", "acq_date", "geometry"]


def write(table: pa.Table, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.unlink(missing_ok=True)
    table = table.select(COLS).replace_schema_metadata({"geo": json.dumps(GEO)})
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        raw = Path(tmp) / "raw.parquet"
        pq.write_table(table, raw, compression="zstd")
        subprocess.run(["gpio", "sort", "hilbert", str(raw), str(dest), "--add-bbox",
                        "--compression", "zstd", "--compression-level", "9",
                        "--row-group-size-mb", "128"], check=True,
                       stdout=subprocess.DEVNULL)
    n = pq.read_metadata(dest).num_rows
    if n != table.num_rows:
        raise SystemExit(f"{dest}: wrote {n} rows, expected {table.num_rows}")
    h = hashlib.sha256()
    with dest.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    tiles = pc.unique(table["tile"])
    return {"rows": n, "tiles": len(tiles), "file_size": dest.stat().st_size,
            "file_checksum": "1220" + h.hexdigest()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("parts")
    ap.add_argument("out")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--base")
    ap.add_argument("--replace")
    a = ap.parse_args()
    files = sorted(Path(a.parts).glob("rows-*.parquet"))
    dset = ds.dataset([str(f) for f in files], format="parquet") if files else None
    prefixes = a.only or sorted({t[:2] for t in pc.unique(dset.to_table(columns=["tile"])["tile"])
                                 .to_pylist()})
    root = Path(a.out) / "canopy-height" / "chm-v2" / "dates"
    stats = {}
    for p in prefixes:
        tables = []
        if dset is not None:
            tables.append(dset.to_table(columns=COLS, filter=pc.starts_with(ds.field("tile"), p)))
        if a.base:
            replace = set(Path(a.replace).read_text().split()) if a.replace else set()
            base = pq.read_table(a.base, columns=COLS)
            keep = pc.invert(pc.is_in(base["tile"], pa.array(sorted(replace), pa.string())))
            tables.insert(0, base.filter(keep))
        table = pa.concat_tables([t.cast(tables[0].schema) for t in tables]) if tables else None
        if table is None or table.num_rows == 0:
            raise SystemExit(f"qk={p}: no rows left. Delete the partition from the bucket "
                             "by hand and remove it from the stats.")
        stats[p] = write(table, root / f"qk={p}" / "acquisition-dates.parquet")
        print(p, stats[p], flush=True)
    out = Path(a.out).parent / "stats" / "chm-v2-dates.json"
    old = json.loads(out.read_text()) if out.exists() else {}
    old.update(stats)
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(old, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
