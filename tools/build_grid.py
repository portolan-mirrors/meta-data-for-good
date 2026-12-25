#!/usr/bin/env python3
"""Build the electrical distribution grid collections from the HDX dataset.

Reads the HDX package record, downloads its 12 resources (six CSVs, six
zipped GeoTIFFs) into WORK/hdx/raw, and writes into OUT/electrical-grid/:

- grid-cells/grid-cells.parquet: one row per CSV row, the Bing (Web Mercator
  quadkey) tile at zoom 15 whose centre the row's lat/lon is, as a polygon.
  Every CSV point sits exactly on a zoom-15 tile centre; the build fails if
  one does not. GeoParquet 1.1, zstd, bbox covering, Hilbert-sorted by gpio.
- grid-cells/<country>/<country>.parquet: the same rows, one file per country,
  for the per-country items.
- grid-cells/grid-cells.pmtiles: the same cells as vector tiles, zooms 0-12.
- grid-rasters/<country>/<country>.tif: each GeoTIFF as a COG. The files have
  no CRS; their grid matches the CSV coordinates in degrees, so EPSG:4326 is
  assigned. Values and nodata (-9999) are unchanged.
- grid-rasters/overview.tif: the six rasters on one 1/90 degree grid, an
  RGBA picture for maps.
- WORK/hdx/grid.json: counts, extents, and the source file sizes and sha256,
  read by tools/make_catalog.py.

    python tools/build_grid.py WORK OUT
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import rasterio
import shapely
from rasterio.enums import ColorInterp, Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject

PACKAGE = "https://data.humdata.org/api/3/action/package_show?id=electricaldistributiongridmaps"
COUNTRIES = {  # resource name stem -> (id, ISO 3166-1 alpha-3, name)
    "cote_divoire": ("cote-divoire", "CIV", "Côte d'Ivoire"),
    "democratic_republic_of_congo": ("dr-congo", "COD", "Democratic Republic of the Congo"),
    "malawi": ("malawi", "MWI", "Malawi"),
    "nigeria": ("nigeria", "NGA", "Nigeria"),
    "uganda": ("uganda", "UGA", "Uganda"),
    "zambia": ("zambia", "ZMB", "Zambia"),
}
Z = 15
RES = 1 / 90


def country_of(name: str) -> str:
    for stem in COUNTRIES:
        if f"electrical_grid_{stem}_" in name:
            return stem
    raise SystemExit(f"resource {name!r} names no known country")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hdx_digest(pkg: dict) -> dict:
    """The change-detection state of the HDX record, as tools/sync.py compares it."""
    res = sorted((x["url"], x.get("size"), x.get("last_modified")) for x in pkg["resources"])
    lines = [json.dumps(x) for x in res]
    return {"metadata_modified": pkg["metadata_modified"], "count": len(lines),
            "sha256": hashlib.sha256("\n".join(lines).encode()).hexdigest()}


def download(work: Path) -> dict:
    with urllib.request.urlopen(PACKAGE, timeout=60) as r:
        pkg = json.load(r)["result"]
    raw = work / "hdx" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    out = {"metadata_modified": pkg["metadata_modified"], "last_modified": pkg["last_modified"],
           "license_id": pkg["license_id"], "state": hdx_digest(pkg), "resources": {}}
    for res in pkg["resources"]:
        stem = country_of(res["name"])
        kind = "csv" if res["format"].upper() == "CSV" else "tif-zip"
        # Always fetched afresh: the files are small, and a same-size replacement
        # must not pass for the cached copy.
        path = raw / res["url"].rsplit("/", 1)[1]
        urllib.request.urlretrieve(res["url"], path)
        out["resources"].setdefault(stem, {})[kind] = {
            "url": res["url"], "name": res["name"], "path": str(path),
            "size": path.stat().st_size, "sha256": sha256(path),
            "last_modified": res["last_modified"]}
    if set(out["resources"]) != set(COUNTRIES):
        raise SystemExit(f"HDX lists {sorted(out['resources'])}, expected {sorted(COUNTRIES)}")
    return out


def tile_of(lon: float, lat: float) -> tuple[int, int]:
    n = 2 ** Z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    tx, ty = math.floor(x), math.floor(y)
    if abs(x - tx - 0.5) > 1e-4 or abs(y - ty - 0.5) > 1e-4:
        raise SystemExit(f"point {lat},{lon} is not a zoom-{Z} tile centre")
    return tx, ty


def tile_bounds(tx: int, ty: int) -> tuple[float, float, float, float]:
    n = 2 ** Z
    lon = lambda x: x / n * 360 - 180  # noqa: E731
    lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))  # noqa: E731
    return lon(tx), lat(ty + 1), lon(tx + 1), lat(ty)


def quadkey(tx: int, ty: int) -> str:
    return "".join(str(((tx >> i) & 1) | (((ty >> i) & 1) << 1)) for i in range(Z - 1, -1, -1))


def build_cells(src: dict, out: Path) -> dict:
    rows = {"country": [], "country_name": [], "quadkey": [], "grid": [], "geometry": []}
    counts = {}
    for stem, (_cid, iso, name) in COUNTRIES.items():
        with open(src[stem]["csv"]["path"], newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != ["lat", "lon", "Electrical Distribution Grid"]:
                raise SystemExit(f"{stem}: unexpected CSV columns {reader.fieldnames}")
            n = 0
            for r in reader:
                tx, ty = tile_of(float(r["lon"]), float(r["lat"]))
                rows["country"].append(iso)
                rows["country_name"].append(name)
                rows["quadkey"].append(quadkey(tx, ty))
                rows["grid"].append(int(r["Electrical Distribution Grid"]))
                rows["geometry"].append(shapely.to_wkb(shapely.box(*tile_bounds(tx, ty))))
                n += 1
        counts[iso] = n
    cdir = out / "electrical-grid" / "grid-cells"
    cdir.mkdir(parents=True, exist_ok=True)
    geo = {"version": "1.1.0", "primary_column": "geometry", "columns": {"geometry": {
        "encoding": "WKB", "geometry_types": ["Polygon"]}}}
    table = pa.table(rows).replace_schema_metadata({"geo": json.dumps(geo)})
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.parquet"
        pq.write_table(table, raw)
        final = cdir / "grid-cells.parquet"
        final.unlink(missing_ok=True)  # gpio will not overwrite
        subprocess.run(["gpio", "sort", "hilbert", str(raw), str(final), "--add-bbox",
                        "--compression", "zstd", "--compression-level", "15"], check=True)
        # One file per country too, for the per-country items.
        per_country = {}
        for _stem, (cid, iso, _name) in COUNTRIES.items():
            sub = table.filter(pc.equal(table["country"], iso))
            raw_c = Path(tmp) / f"{cid}.parquet"
            pq.write_table(sub, raw_c)
            dest = cdir / cid / f"{cid}.parquet"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.unlink(missing_ok=True)
            subprocess.run(["gpio", "sort", "hilbert", str(raw_c), str(dest), "--add-bbox",
                            "--compression", "zstd", "--compression-level", "15"], check=True)
            if pq.read_metadata(dest).num_rows != counts[iso]:
                raise SystemExit(f"{dest}: row count differs from the CSV")
            gb = shapely.total_bounds(shapely.from_wkb(sub["geometry"].to_pylist()))
            per_country[cid] = {"iso": iso, "rows": counts[iso],
                                "bbox": [float(x) for x in gb]}
        seq = Path(tmp) / "cells.geojsonl"
        with seq.open("w") as f:
            for i in range(len(rows["quadkey"])):
                g = shapely.from_wkb(rows["geometry"][i])
                f.write(json.dumps({"type": "Feature", "properties": {
                    "country": rows["country"][i], "quadkey": rows["quadkey"][i],
                    "grid": rows["grid"][i]}, "geometry": shapely.geometry.mapping(g)}) + "\n")
        subprocess.run(["tippecanoe", "-q", "-o", str(cdir / "grid-cells.pmtiles"), "--force",
                        "-l", "grid_cells", "-Z", "0", "-z", "12", "--drop-densest-as-needed",
                        "--coalesce-densest-as-needed", "--extend-zooms-if-still-dropping",
                        "-n", "Electrical distribution grid cells",
                        "-A", "Meta Data for Good, CC BY 4.0", str(seq)], check=True)
    b = shapely.total_bounds(shapely.from_wkb(rows["geometry"]))
    return {"rows": sum(counts.values()), "per_country": counts, "bbox": [float(x) for x in b],
            "files": per_country}


def build_rasters(src: dict, work: Path, out: Path) -> dict:
    rdir = out / "electrical-grid" / "grid-rasters"
    tifs = work / "hdx" / "tif"
    tifs.mkdir(parents=True, exist_ok=True)
    info = {}
    for stem, (cid, iso, name) in COUNTRIES.items():
        with zipfile.ZipFile(src[stem]["tif-zip"]["path"]) as z:
            members = [m for m in z.namelist()
                       if m.endswith(".tif") and not m.startswith("__MACOSX/")]
            if len(members) != 1:
                raise SystemExit(f"{stem}: zip holds {members}")
            tif = tifs / f"{cid}.tif"
            tif.write_bytes(z.read(members[0]))
        dst = rdir / cid / f"{cid}.tif"
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gdal_translate", "-q", "-of", "COG", "-a_srs", "EPSG:4326",
                        "-co", "COMPRESS=DEFLATE", "-co", "PREDICTOR=3", "-co", "BLOCKSIZE=512",
                        "-co", "OVERVIEW_RESAMPLING=NEAREST", "-co", "STATISTICS=YES",
                        str(tif), str(dst)], check=True)
        with rasterio.open(dst) as r:
            a = r.read(1, masked=True)
            info[cid] = {"iso": iso, "name": name, "bbox": list(r.bounds),
                         "shape": [r.height, r.width], "transform": list(r.transform)[:6],
                         "cells": int(a.count()), "nodata": r.nodata,
                         "values": sorted({float(v) for v in np.unique(a.compressed())}),
                         "source_member": members[0]}
    # The overview: every raster on one 1/90 degree grid, grid cells in red.
    w = min(v["bbox"][0] for v in info.values()); s = min(v["bbox"][1] for v in info.values())
    e = max(v["bbox"][2] for v in info.values()); n = max(v["bbox"][3] for v in info.values())
    w, s, e, n = math.floor(w), math.floor(s), math.ceil(e), math.ceil(n)
    shape = (round((n - s) / RES), round((e - w) / RES))
    grid = np.zeros(shape, np.uint8)
    for cid in info:
        with rasterio.open(rdir / cid / f"{cid}.tif") as r:
            tmp = np.zeros(shape, np.float32)
            reproject(r.read(1), tmp, src_transform=r.transform, src_crs=r.crs,
                      src_nodata=r.nodata, dst_transform=from_origin(w, n, RES, RES),
                      dst_crs="EPSG:4326", dst_nodata=0, resampling=Resampling.max)
            grid[tmp > 0] = 1
    rgba = np.zeros((4,) + shape, np.uint8)
    rgba[0][grid == 1], rgba[1][grid == 1], rgba[2][grid == 1] = 214, 39, 40
    rgba[3][grid == 1] = 255
    prof = {"driver": "COG", "width": shape[1], "height": shape[0], "count": 4,
            "dtype": "uint8", "crs": "EPSG:4326", "transform": from_origin(w, n, RES, RES),
            "compress": "DEFLATE", "blocksize": 512, "photometric": "RGB",
            "overview_resampling": "nearest"}
    with rasterio.open(rdir / "overview.tif", "w", **prof) as dst:
        dst.colorinterp = [ColorInterp.red, ColorInterp.green, ColorInterp.blue,
                           ColorInterp.alpha]
        dst.write(rgba)
        dst.update_tags(method="The six country rasters resampled (max) to 1/90 degree; "
                               "red where a cell has a modelled grid line")
    return {"countries": info, "overview": {"bbox": [w, s, e, n], "shape": list(shape)}}


def main() -> None:
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    src = download(work)
    stats = {"hdx": {k: v for k, v in src.items() if k != "resources"},
             "resources": {k: {kk: {x: y for x, y in vv.items() if x != "path"}
                               for kk, vv in v.items()} for k, v in src["resources"].items()},
             "cells": build_cells(src["resources"], out),
             "rasters": build_rasters(src["resources"], work, out)}
    (work / "hdx" / "grid.json").write_text(json.dumps(stats, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(stats["cells"]["per_country"]))


if __name__ == "__main__":
    main()
