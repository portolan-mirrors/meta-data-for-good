#!/usr/bin/env python3
"""Build the overview COGs: small RGBA pictures of each tiled layer.

The imagery stays in the publisher's bucket, which sends no CORS headers, so
a browser cannot draw it. Each collection gets one hosted overview instead,
built from the publisher's own lower-resolution data:

- chm-v2 and chm-v2-10m-mean: the 4,376 CHMv2 10 m mean tiles, each read at
  256 px from its internal overviews (EPSG:3857, about 1.2 km at the equator).
- chm-v2-10m-p95: the same from the 10 m p95 tiles.
- chm-v1 and chm-v1-downsampled: the 365 CHMv1 1/4000 degree p95 tiles, each
  read whole (they are stripped GeoTIFFs with no overviews) and averaged to
  1/100 degree (EPSG:4326).
- hrsl-<layer>: the tiles the layer's -latest.vrt lists, each read from its
  1/32 internal overview (32 arc-seconds, EPSG:4326). The publisher built
  those overviews by summing, so each overview pixel holds the people in its
  32 x 32 arc-second cell; dividing by the cell's area gives people per km2.

Values are binned into the colours in BINS and written as an 8-bit RGBA COG,
alpha 0 where there is no data. A picture for maps, not data.

    python tools/make_overviews.py LISTING_DIR OUT_DIR [names...]
"""
from __future__ import annotations

import math
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import ColorInterp, Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

HTTPS = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com"
WORKERS = 16
GDAL_ENV = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "8",
            "GDAL_HTTP_RETRY_DELAY": "3", "VSI_CACHE": "FALSE",
            "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif"}
R = 6378137.0
WORLD = 2 * math.pi * R

# (upper bound, colour) per bin; values at or above the last bound take the last colour.
HEIGHT_BINS = [(1, "#efe9dc"), (3, "#d9f0a3"), (5, "#addd8e"), (10, "#78c679"),
               (15, "#41ab5d"), (20, "#238443"), (25, "#006837"), (None, "#00391f")]
POP_BINS = [(10, "#fcfdbf"), (25, "#fecf92"), (50, "#fea16e"), (100, "#f6705b"),
            (250, "#de4968"), (500, "#b5367a"), (1000, "#8c2981"), (2500, "#5f187f"),
            (None, "#2a1060")]


def rgb(h: str) -> tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def colorize(values: np.ndarray, valid: np.ndarray, bins) -> np.ndarray:
    out = np.zeros((4,) + values.shape, np.uint8)
    edges = [b for b, _ in bins[:-1]]
    idx = np.digitize(values, edges)
    for i, (_, c) in enumerate(bins):
        m = valid & (idx == i)
        for band, v in enumerate(rgb(c)):
            out[band][m] = v
    out[3][valid] = 255
    return out


def write_rgba(rgba: np.ndarray, crs: str, transform, out: Path, tags: dict) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    profile = {"driver": "COG", "width": rgba.shape[2], "height": rgba.shape[1], "count": 4,
               "dtype": "uint8", "crs": crs, "transform": transform, "compress": "DEFLATE",
               "level": 9, "blocksize": 512, "photometric": "RGB",
               "overview_resampling": "nearest", "bigtiff": "IF_SAFER", "num_threads": 8}
    with rasterio.open(out, "w", **profile) as dst:
        dst.colorinterp = [ColorInterp.red, ColorInterp.green, ColorInterp.blue,
                           ColorInterp.alpha]
        dst.write(rgba)
        dst.update_tags(**tags)
        for b in range(4):
            band = rgba[b] if b == 3 else rgba[b][rgba[3] == 255]
            if band.size:
                dst.update_tags(b + 1, STATISTICS_MINIMUM=int(band.min()),
                                STATISTICS_MAXIMUM=int(band.max()),
                                STATISTICS_MEAN=f"{band.mean():.4f}",
                                STATISTICS_STDDEV=f"{band.std():.4f}",
                                STATISTICS_VALID_PERCENT=f"{100 * band.size / rgba[3].size:.4f}")


def read_tsv(path: Path):
    for line in path.read_text().splitlines():
        key, size, etag, lm = line.split("\t")
        yield key, int(size), etag, lm


def quadkey_xy(qk: str) -> tuple[int, int]:
    x = y = 0
    for c in qk:
        d = int(c)
        x, y = x * 2 + (d & 1), y * 2 + (d >> 1)
    return x, y


def mosaic_quadkeys(keys: list[str], level: int, px: int, nodata: int) -> tuple:
    """Mean of each level-`level` quadkey tile at px x px, in one EPSG:3857 grid."""
    xy = {k: quadkey_xy(re.search(r"(\d+)\.tif$", k).group(1)) for k in keys}
    x0 = min(v[0] for v in xy.values()); x1 = max(v[0] for v in xy.values()) + 1
    y0 = min(v[1] for v in xy.values()); y1 = max(v[1] for v in xy.values()) + 1
    grid = np.full(((y1 - y0) * px, (x1 - x0) * px), nodata, np.uint8)

    def read(k):
        with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{HTTPS}/{k}") as src:
            return k, src.read(1, out_shape=(px, px), resampling=Resampling.average)

    with ThreadPoolExecutor(WORKERS) as pool:
        for i, (k, a) in enumerate(pool.map(read, keys), 1):
            x, y = xy[k]
            grid[(y - y0) * px:(y - y0 + 1) * px, (x - x0) * px:(x - x0 + 1) * px] = a
            if i % 500 == 0:
                print(f"  {i}/{len(keys)}", flush=True)
    tile = WORLD / 2 ** level
    transform = from_origin(-WORLD / 2 + x0 * tile, WORLD / 2 - y0 * tile, tile / px, tile / px)
    return grid, transform


def chm_v2_overview(listing: Path, out: Path, stat: str) -> None:
    keys = [k for k, *_ in read_tsv(listing) if k.endswith(".tif") and "/chm/" in k]
    grid, transform = mosaic_quadkeys(keys, 7, 256, 255)
    valid = grid != 255
    rgba = colorize(grid.astype(np.float32), valid, HEIGHT_BINS)
    write_rgba(rgba, "EPSG:3857", transform, out, {
        "source": f"{HTTPS}/{keys[0].rsplit('/', 1)[0]}/",
        "method": f"CHMv2 10 m {stat} tiles, each averaged to 256 px from its internal "
                  "overviews, then binned to colours (metres): 0-1, 1-3, 3-5, 5-10, 10-15, "
                  "15-20, 20-25, 25+"})


def chm_v1_overview(listing: Path, out: Path) -> None:
    keys = [k for k, *_ in read_tsv(listing) if k.endswith("_p95.tif")]
    res, px = 0.01, 1000
    pos = {}
    for k in keys:
        m = re.search(r"lat=(-?[\d.]+)_lon=(-?[\d.]+)_p95", k)
        west = float(m.group(2))
        # A few files are named and georeferenced at 180 to 190 east: the
        # same ground as 180 to 170 west.
        pos[k] = (west - 360 if west >= 180 else west, float(m.group(1)))   # (west, north)
    west = min(p[0] for p in pos.values()); east = max(p[0] for p in pos.values()) + 10
    north = max(p[1] for p in pos.values()); south = min(p[1] for p in pos.values()) - 10
    grid = np.full((round((north - south) / res), round((east - west) / res)), np.nan,
                   np.float32)

    def read(k):
        with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{HTTPS}/{k}") as src:
            b = src.bounds
            left = b.left - 360 if b.left >= 180 else b.left
            if (round(left, 6), round(b.top, 6)) != pos[k] or src.width != 40000:
                raise SystemExit(f"{k}: bounds {b} or size do not match the file name")
            # The files declare no nodata; the publisher's readme gives 65535. Declare it
            # through a VRT so the averaging skips it.
            with WarpedVRT(src, src_nodata=65535, nodata=65535) as vrt:
                a = vrt.read(1, out_shape=(px, px), resampling=Resampling.average,
                             masked=True)
            return k, a.astype(np.float32).filled(np.nan) / 100.0   # cm to m

    with ThreadPoolExecutor(WORKERS) as pool:
        for i, (k, a) in enumerate(pool.map(read, keys), 1):
            w, n = pos[k]
            r, c = round((north - n) / res), round((w - west) / res)
            grid[r:r + px, c:c + px] = a
            if i % 50 == 0:
                print(f"  {i}/{len(keys)}", flush=True)
    valid = ~np.isnan(grid)
    rgba = colorize(np.nan_to_num(grid), valid, HEIGHT_BINS)
    write_rgba(rgba, "EPSG:4326", from_origin(west, north, res, res), out, {
        "source": f"{HTTPS}/{keys[0].rsplit('/', 1)[0]}/",
        "method": "CHMv1 1/4000 degree p95 tiles, averaged to 1/100 degree, then binned to "
                  "colours (metres): 0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25, 25+"})


def hrsl_overview(vrt: Path, layer: str, out: Path) -> None:
    srcs = re.findall(r'<SourceFilename relativeToVRT="1">([^<]+)</SourceFilename>',
                      vrt.read_text())
    keys = [f"hrsl-cogs/{layer}/{s}" for s in srcs]
    res = 32 / 3600
    west, east, south, north = -180.0, 180.0, -60.0, 75.0
    grid = np.full((round((north - south) / res), round((east - west) / res)), np.nan,
                   np.float32)

    def read(k):
        with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{HTTPS}/{k}") as src:
            h, w = max(1, round(src.height / 32)), max(1, round(src.width / 32))
            a = src.read(1, out_shape=(h, w), resampling=Resampling.average, masked=True)
            return k, src.bounds, a.filled(np.nan).astype(np.float32)

    with ThreadPoolExecutor(WORKERS) as pool:
        for i, (k, b, a) in enumerate(pool.map(read, keys), 1):
            r, c = round((north - b.top) / res), round((b.left - west) / res)
            r0, c0 = max(r, 0), max(c, 0)
            sub = a[r0 - r:, c0 - c:]
            sub = sub[:grid.shape[0] - r0, :grid.shape[1] - c0]
            tgt = grid[r0:r0 + sub.shape[0], c0:c0 + sub.shape[1]]
            np.copyto(tgt, sub, where=~np.isnan(sub))
    valid = ~np.isnan(grid)
    lat = north - (np.arange(grid.shape[0]) + 0.5) * res
    side_km = res * math.pi / 180 * R / 1000
    area = side_km * side_km * np.cos(np.radians(lat))
    rgba = colorize(np.nan_to_num(grid) / area[:, None], valid, POP_BINS)
    write_rgba(rgba, "EPSG:4326", from_origin(west, north, res, res), out, {
        "source": f"{HTTPS}/hrsl-cogs/{layer}/{vrt.name}",
        "method": "Each tile the -latest.vrt lists, read from its 1/32 internal overview "
                  "(the publisher summed the people per 32 arc-second cell), divided by the "
                  "cell area, then binned to colours (people per km2): 0-10, 10-25, 25-50, "
                  "50-100, 100-250, 250-500, 500-1000, 1000-2500, 2500+"})


def main() -> None:
    listing, out = Path(sys.argv[1]), Path(sys.argv[2])
    names = sys.argv[3:]
    for name in names:
        print(name, flush=True)
        if name == "chm-v2-10m-mean":
            chm_v2_overview(listing / "chm-v2-10m-mean.tsv",
                            out / "canopy-height/chm-v2-10m/overview-mean.tif", "mean")
        elif name == "chm-v2-10m-p95":
            chm_v2_overview(listing / "chm-v2-10m-p95.tsv",
                            out / "canopy-height/chm-v2-10m/overview-p95.tif", "p95")
        elif name == "chm-v1":
            chm_v1_overview(listing / "chm-v1-downsampled.tsv",
                            out / "canopy-height/chm-v1/overview.tif")
        elif name.startswith("hrsl_"):
            hrsl_overview(listing.parent / "upstream" / "hrsl-cogs" / name / f"{name}-latest.vrt", name,
                          out / f"population-density/{name.replace('_', '-')}/overview.tif")
        else:
            raise SystemExit(f"unknown overview {name}")


if __name__ == "__main__":
    main()
