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

Only each tile's active batch is read (tools/v2_batches.py), so a resumed
or repeated conversion never doubles a tile's polygons.

    python tools/build_dates.py PARTS OUT --listing WORK/listing/chm-v2.tsv [--only NN ...]
    python tools/build_dates.py PARTS OUT --only NN --base FILE --replace TILES.txt
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
from convert_dates import polygonal  # noqa: E402
from v2_batches import active, listing_etags  # noqa: E402

GEO = {"version": "1.1.0", "primary_column": "geometry",
       "columns": {"geometry": {"encoding": "WKB",
                                "geometry_types": ["Polygon", "MultiPolygon"]}}}
COLS = ["tile", "acq_date", "geometry"]
V2_META = "forests/v2/global/dinov3_global_chm_v2_ml3/metadata/"
WORLD = "{'min_x': -180, 'min_y': -90, 'max_x': 180, 'max_y': 90}"
TYPE_NAMES = {"POLYGON": "Polygon", "MULTIPOLYGON": "MultiPolygon"}
POLYGONAL = [3, 6]  # shapely type ids of Polygon and MultiPolygon
# About 35 MB of compressed footprints per row group (~4.5 kB per polygon on disk).
ROW_GROUP_ROWS = 8000


def polygon_rows(table: pa.Table) -> pa.Table:
    """The rows as polygons only: what make_valid reduced to lines or points goes.

    Batches converted before tools/convert_dates.py kept only polygons can hold
    lines, points or geometry collections; this applies the same rule to them.
    """
    geoms = shapely.from_wkb(table["geometry"].to_numpy(zero_copy_only=False))
    bad = ~np.isin(shapely.get_type_id(geoms), POLYGONAL) | shapely.is_empty(geoms)
    if not bad.any():
        return table
    fixed = [polygonal(g) for g in geoms[bad]]
    wkb = np.array(table["geometry"].to_pylist(), dtype=object)
    wkb[bad] = [shapely.to_wkb(g) for g in fixed]
    keep = np.ones(len(geoms), dtype=bool)
    keep[np.flatnonzero(bad)[[g.is_empty for g in fixed]]] = False
    table = table.set_column(table.schema.get_field_index("geometry"), "geometry",
                             pa.array(wkb.tolist(), pa.large_binary()))
    return table.filter(pa.array(keep))


def write(table: pa.Table, dest: Path) -> dict | None:
    """Write one partition; None when no row has a polygon (the partition is gone)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.unlink(missing_ok=True)
    rows = polygon_rows(table.select(COLS))
    if rows.num_rows != table.num_rows:
        print(f"{dest.parent.name}: dropped {table.num_rows - rows.num_rows} rows "
              "with no polygon", flush=True)
    if rows.num_rows == 0:
        return None
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    con.execute("SET arrow_large_buffer_size = true")  # partitions pass 2 GB of WKB
    con.register("rows", rows)
    # Hilbert order of the bbox centres over the whole globe, then tile, date and
    # the WKB itself, so that a rebuild from the same rows writes the same bytes.
    out = con.sql(f"""
        WITH g AS (SELECT tile, acq_date, geometry, ST_GeomFromWKB(geometry) AS gg FROM rows)
        SELECT tile, acq_date, geometry,
               {{'xmin': ST_XMin(gg), 'ymin': ST_YMin(gg),
                 'xmax': ST_XMax(gg), 'ymax': ST_YMax(gg)}} AS bbox,
               ST_GeometryType(gg)::VARCHAR AS gtype
        FROM g
        ORDER BY ST_Hilbert((ST_XMin(gg) + ST_XMax(gg)) / 2, (ST_YMin(gg) + ST_YMax(gg)) / 2,
                             {WORLD}::BOX_2D), tile, acq_date, geometry
    """).to_arrow_table()
    con.close()
    types = sorted({TYPE_NAMES.get(t, t) for t in pc.unique(out["gtype"]).to_pylist()})
    if not set(types) <= set(TYPE_NAMES.values()):
        raise SystemExit(f"{dest}: unexpected geometry types {types}")
    out = out.drop_columns(["gtype"])
    b = out["bbox"].combine_chunks()
    bbox = [pc.min(b.field("xmin")).as_py(), pc.min(b.field("ymin")).as_py(),
            pc.max(b.field("xmax")).as_py(), pc.max(b.field("ymax")).as_py()]
    geo = json.loads(json.dumps(GEO))
    geo["columns"]["geometry"].update({"geometry_types": types, "bbox": bbox, "covering": {
        "bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}}})
    out = out.replace_schema_metadata({"geo": json.dumps(geo)})
    tmp = dest.with_suffix(".tmp")
    pq.write_table(out, tmp, compression="zstd", compression_level=9,
                   row_group_size=ROW_GROUP_ROWS)
    tmp.replace(dest)
    n = pq.read_metadata(dest).num_rows
    if n != rows.num_rows:
        raise SystemExit(f"{dest}: wrote {n} rows, expected {rows.num_rows}")
    h = hashlib.sha256()
    with dest.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    tiles = pc.unique(out["tile"])
    return {"rows": n, "tiles": len(tiles), "file_size": dest.stat().st_size,
            "file_checksum": "1220" + h.hexdigest()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("parts")
    ap.add_argument("out")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--base")
    ap.add_argument("--replace")
    ap.add_argument("--listing", help="WORK/listing/chm-v2.tsv: use only batches at the "
                                      "listed ETags")
    a = ap.parse_args()
    if a.base and (not a.only or len(a.only) != 1):
        ap.error("--base rebuilds one partition: give exactly one --only prefix")
    if not a.only and not a.listing:
        ap.error("a full build needs --listing, to check that every date file is converted")
    parts = Path(a.parts)
    etags = listing_etags(Path(a.listing), V2_META) if a.listing else None
    tags, _rows = active(parts, etags)
    if etags is not None and not a.only and set(tags) != set(etags):
        # A full build must not mistake an unfinished conversion for removed tiles.
        raise SystemExit(f"{len(set(etags) - set(tags))} listed date files have no "
                         "conversion at their ETag: finish tools/convert_dates.py first")
    prefixes = a.only or sorted({t[:2] for t in tags})
    replace = set(Path(a.replace).read_text().split()) if a.replace else set()
    by_tag: dict[str, list[str]] = defaultdict(list)
    for tile, tag in tags.items():
        # Over a base, only the replaced tiles come from the batches; the rest stay as
        # the base has them, so no tile appears twice.
        if tile[:2] in prefixes and (not a.base or tile in replace):
            by_tag[tag].append(tile)
    def pieces(p: str) -> list[pa.Table]:
        """The active rows of partition p, read from the batches that hold its tiles.

        One partition at a time: all of them at once outgrow 80 GB of memory."""
        out = []
        for tag, tiles in sorted(by_tag.items()):
            mine = sorted(t for t in tiles if t.startswith(p))
            if mine:
                t = pq.read_table(parts / f"rows-{tag}.parquet", columns=COLS)
                out.append(t.filter(pc.is_in(t["tile"], pa.array(mine, pa.string()))))
        return out

    root = Path(a.out) / "canopy-height" / "chm-v2" / "dates"
    out = Path(a.out).parent / "stats" / "chm-v2-dates.json"
    stats = json.loads(out.read_text()) if out.exists() else {}
    if not a.only:
        # A full build: a partition with no converted tile left is gone, whether the
        # stats or only the staging tree still has it.
        staged = {d.name.removeprefix("qk=") for d in root.glob("qk=*")}
        for p in sorted((set(stats) | staged) - set(prefixes)):
            print(f"qk={p}: no tiles left; partition dropped", flush=True)
            stats.pop(p, None)
            if (root / f"qk={p}").exists():
                shutil.rmtree(root / f"qk={p}")  # a failure stops the build
    for p in prefixes:
        tables = pieces(p)
        if a.base:
            base = pq.read_table(a.base, columns=COLS)
            keep = pc.invert(pc.is_in(base["tile"], pa.array(sorted(replace), pa.string())))
            tables.insert(0, base.filter(keep))
        if not tables or sum(t.num_rows for t in tables) == 0:
            # Every tile of the partition is gone: no file, and no stats entry.
            # tools/sync.py stops before publishing until the bucket object is retired.
            print(f"qk={p}: no rows left; partition dropped", flush=True)
            stats.pop(p, None)
            (root / f"qk={p}" / "acquisition-dates.parquet").unlink(missing_ok=True)
            continue
        table = pa.concat_tables([t.cast(tables[0].schema) for t in tables])
        written = write(table, root / f"qk={p}" / "acquisition-dates.parquet")
        if written is None:
            print(f"qk={p}: no polygon left; partition dropped", flush=True)
            stats.pop(p, None)
            continue
        stats[p] = written
        print(p, stats[p], flush=True)
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(stats, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
