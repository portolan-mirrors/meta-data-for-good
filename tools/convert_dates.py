#!/usr/bin/env python3
"""Convert CHMv2's per-tile observation-date GeoJSON files to GeoParquet rows.

Each tile `forests/v2/global/dinov3_global_chm_v2_ml3/metadata/<quadkey>.geojson`
holds a few polygons, each with one `acq_date`: the date of the satellite image
the canopy height model read there. The polygons trace pixel edges at about
1.2 m, so the files are large (1.6 TB in all). This script reads each file
once and writes:

- one row per polygon: `tile`, `acq_date` (date), and the geometry simplified
  with a tolerance of TOLERANCE degrees (about 3 m at the equator, under three
  1.2 m pixels), topology preserved and made valid;
- one summary row per tile: the sorted distinct dates, the first and last,
  the polygon count, the vertex count before and after simplification, the
  share of the tile's polygon area per date (planar degrees weighted by
  cos(latitude)), and the sha256 and size of the source file.

Rows are written in batches to OUT/parts/. A file already converted at the
same ETag is skipped, so a rerun resumes and a sync converts only what changed.

    python tools/convert_dates.py LISTING.tsv OUT [--workers 16]

LISTING.tsv has `key<TAB>size<TAB>etag` per metadata file.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import sys
import time
import urllib.request
from multiprocessing import Pool
from pathlib import Path

import orjson
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

BASE = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/"
TOLERANCE = 3e-5
BATCH = 400

ROW_SCHEMA = pa.schema([
    ("tile", pa.string()),
    ("acq_date", pa.date32()),
    ("geometry", pa.binary()),
])
SUM_SCHEMA = pa.schema([
    ("tile", pa.string()),
    ("etag", pa.string()),
    ("file_size", pa.int64()),
    ("file_sha256", pa.string()),
    # Rows written to the batch. For batches converted before conversion kept only
    # polygons, tools/build_dates.py may publish fewer (it drops rows with no polygon).
    ("n_polygons", pa.int32()),
    ("acq_dates", pa.list_(pa.date32())),
    ("date_shares", pa.list_(pa.float64())),
    ("first_date", pa.date32()),
    ("last_date", pa.date32()),
    ("vertices_source", pa.int64()),
    ("vertices_simplified", pa.int64()),
])


def fetch(key: str) -> bytes:
    for attempt in range(6):
        try:
            with urllib.request.urlopen(BASE + key, timeout=300) as r:
                return r.read()
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError


def convert(job: tuple[str, int, str]):
    import datetime as dt
    key, size, etag = job
    tile = key.rsplit("/", 1)[1].removesuffix(".geojson")
    data = fetch(key)
    if len(data) != size:
        raise RuntimeError(f"{key}: got {len(data)} bytes, listing says {size}")
    sha = hashlib.sha256(data).hexdigest()
    doc = orjson.loads(data)
    del data
    rows = []
    area: dict = {}
    v0 = v1 = 0
    for f in doc.get("features", []):
        d = dt.date.fromisoformat(f["properties"]["acq_date"])
        g = shapely.from_geojson(orjson.dumps(f["geometry"]))
        v0 += shapely.get_num_coordinates(g)
        s = shapely.make_valid(shapely.simplify(g, TOLERANCE, preserve_topology=True))
        if s.geom_type not in ("Polygon", "MultiPolygon"):
            # make_valid can reduce a sliver to lines or points, alone or beside
            # polygons in a collection: keep only the area.
            s = polygonal(s)
        if s.is_empty:
            continue
        v1 += shapely.get_num_coordinates(s)
        c = s.centroid
        area[d] = area.get(d, 0.0) + s.area * math.cos(math.radians(c.y))
        rows.append((tile, d, shapely.to_wkb(s)))
    dates = sorted(area)
    tot = sum(area.values()) or 1.0
    summary = (tile, etag, size, sha, len(rows), dates, [area[d] / tot for d in dates],
               dates[0] if dates else None, dates[-1] if dates else None, v0, v1)
    return rows, summary


def polygons_of(g) -> list:
    """Every Polygon in a geometry, through nested collections and multi-geometries."""
    if g.geom_type == "Polygon":
        return [] if g.is_empty else [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for part in shapely.get_parts(g) for p in polygons_of(part)]
    return []


def polygonal(g):
    """The polygons of a geometry as one MultiPolygon (empty if it has none)."""
    polys = polygons_of(g)
    return shapely.MultiPolygon(polys) if polys else shapely.Polygon()


def write_batch(out: Path, n: int, rows: list, sums: list) -> None:
    parts = out / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    t = pa.Table.from_pylist([dict(zip(ROW_SCHEMA.names, r)) for r in rows], schema=ROW_SCHEMA)
    s = pa.Table.from_pylist([dict(zip(SUM_SCHEMA.names, r)) for r in sums], schema=SUM_SCHEMA)
    tag = f"{os.getpid()}-{int(time.time() * 1000)}-{n:06d}"
    pq.write_table(t, parts / f"rows-{tag}.parquet.tmp", compression="zstd")
    pq.write_table(s, parts / f"summary-{tag}.parquet.tmp", compression="zstd")
    # Summary last: a summary file marks its tiles done, so it must not
    # exist without its rows.
    (parts / f"rows-{tag}.parquet.tmp").rename(parts / f"rows-{tag}.parquet")
    (parts / f"summary-{tag}.parquet.tmp").rename(parts / f"summary-{tag}.parquet")


def done_set(out: Path) -> dict[str, str]:
    done = {}
    for f in sorted((out / "parts").glob("summary-*.parquet")):
        for tile, etag in zip(*pq.read_table(f, columns=["tile", "etag"]).to_pydict().values()):
            done[tile] = etag
    return done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("listing")
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    out = Path(a.out)
    for f in (out / "parts").glob("*.tmp"):
        f.unlink()
    jobs = []
    for line in Path(a.listing).read_text().splitlines():
        key, size, etag = line.split("\t")
        jobs.append((key, int(size), etag))
    done = done_set(out)
    todo = [j for j in jobs
            if done.get(j[0].rsplit("/", 1)[1].removesuffix(".geojson")) != j[2]]
    print(f"{len(jobs)} files, {len(jobs) - len(todo)} already converted, {len(todo)} to go",
          flush=True)
    # Largest first, so the long files do not straggle at the end.
    todo.sort(key=lambda j: -j[1])
    rows, sums, n, t0, nbytes = [], [], 0, time.time(), 0
    with Pool(a.workers, maxtasksperchild=200) as pool:
        for r, s in pool.imap_unordered(convert, todo, chunksize=1):
            rows += r
            sums.append(s)
            nbytes += s[2]
            if len(sums) >= BATCH:
                n += 1
                write_batch(out, n, rows, sums)
                rows, sums = [], []
                el = time.time() - t0
                print(f"{n * BATCH} files, {nbytes / 1e9:.1f} GB, {nbytes / el / 1e6:.0f} MB/s",
                      flush=True)
    if sums:
        write_batch(out, n + 1, rows, sums)
    print("done", flush=True)


if __name__ == "__main__":
    sys.exit(main())
