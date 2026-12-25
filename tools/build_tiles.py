#!/usr/bin/env python3
"""Build the tile-footprint files of each tiled collection.

- `tiles.parquet` for chm-v1, chm-v2 and chm-v2-10m: the publisher's own
  `tiles.geojson` (one polygon per quadkey tile) as GeoParquet 1.1, with its
  properties unchanged, a bbox covering column, Hilbert-sorted by gpio.
- `tiles.pmtiles` for every tiled collection: the footprints from the index
  partitions, with the fields the styles read (first and last acquisition
  year, release), as vector tiles.

    python tools/build_tiles.py WORK OUT [collection ...]
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_index import HRSL_LAYERS, V1, V2, V2M  # noqa: E402

PATHS = {"chm-v1": "canopy-height/chm-v1", "chm-v2": "canopy-height/chm-v2",
         "chm-v2-10m": "canopy-height/chm-v2-10m",
         "chm-v1-downsampled": "canopy-height/chm-v1-downsampled"}
for _layer, (_cid, *_r) in HRSL_LAYERS.items():
    PATHS[_cid] = f"population-density/{_cid}"
TILE_INDEX = {"chm-v1": V1, "chm-v2": V2, "chm-v2-10m": V2M}
MAXZOOM = {"chm-v1": 9, "chm-v2": 10, "chm-v2-10m": 7, "chm-v1-downsampled": 5}


def tiles_parquet(work: Path, out: Path, cid: str) -> None:
    src = work / "upstream" / TILE_INDEX[cid] / "tiles.geojson"
    dest = out / PATHS[cid] / "tiles.parquet"
    dest.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.parquet"
        import geopandas as gpd
        gdf = gpd.read_file(src)
        if gdf.crs is None:
            gdf = gdf.set_crs("OGC:CRS84")
        gdf.to_parquet(raw, index=False)
        subprocess.run(["gpio", "sort", "hilbert", str(raw), str(dest), "--add-bbox",
                        "--compression", "zstd", "--compression-level", "15"], check=True)
    con = duckdb.connect()
    n = con.execute(f"SELECT count(*) FROM read_parquet('{dest}')").fetchone()[0]
    m = len(json.loads(src.read_text())["features"])
    if n != m:
        raise SystemExit(f"{dest}: {n} rows, the GeoJSON has {m}")


def footprints(out: Path, cid: str) -> None:
    d = out / PATHS[cid]
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    if cid.startswith("hrsl-"):
        props = """id, "hrsl:version" AS version,
                   split_part("hrsl:version", '.', 1) || '.' ||
                   split_part("hrsl:version", '.', 2) AS release,
                   strftime(datetime, '%Y-%m-%d') AS released"""
    else:
        # Undated tiles carry the collection's whole span in the index; their
        # footprints get no year, so the styles draw them as "unknown".
        props = """id, CASE WHEN dated THEN year(start_datetime) END AS first_year,
                   CASE WHEN dated THEN year(end_datetime) END AS last_year"""
    layer = "tiles"
    with tempfile.TemporaryDirectory() as tmp:
        seq = Path(tmp) / "tiles.geojsonl"
        rows = con.execute(f"""
            SELECT {props}, ST_AsGeoJSON(geometry) AS g
            FROM read_parquet('{d}/index/*/items.parquet')""").fetchall()
        cols = [c[0] for c in con.description]
        with seq.open("w") as f:
            for r in rows:
                p = {k: v for k, v in zip(cols[:-1], r[:-1]) if v is not None}
                f.write(json.dumps({"type": "Feature", "properties": p,
                                    "geometry": json.loads(r[-1])}) + "\n")
        maxz = MAXZOOM.get(cid, 6)
        subprocess.run(["tippecanoe", "-q", "-o", str(d / "tiles.pmtiles"), "--force",
                        "-l", layer, "-Z", "0", "-z", str(maxz), "--no-feature-limit",
                        "--no-tile-size-limit", "--detect-shared-borders",
                        "-n", f"{cid} tile footprints", "-A", "Meta Data for Good, CC BY 4.0",
                        str(seq)], check=True)


def main() -> None:
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    for cid in sys.argv[3:] or list(PATHS):
        if cid in TILE_INDEX:
            tiles_parquet(work, out, cid)
        footprints(out, cid)
        print(cid, flush=True)


if __name__ == "__main__":
    main()
