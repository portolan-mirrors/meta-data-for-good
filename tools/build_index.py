#!/usr/bin/env python3
"""Build the STAC-GeoParquet tile indexes and their statistics.

One index per tiled collection, one Hive partition per group of tiles, each a
STAC-GeoParquet file of one row per publisher tile. The rows link the tiles
where they sit in the publisher's bucket. Nothing here reads a tile: the
inputs are the publisher's listings (tools/list_upstream.py), its tile-index
GeoJSON files and VRTs, the observation-date summaries (tools/convert_dates.py),
the CHMv1 acquisition-date raster, and the HRSL sha256 digests
(tools/hash_objects.py).

    python tools/build_index.py WORK OUT [collection ...] [--v2-summaries=FILE]

WORK holds listing/, upstream/, v2dates/, hrsl/sha256.tsv and
publish/canopy-height/chm-v1/acquisition-date.tif. OUT is the staging tree
(data_dir). Writes OUT/<path>/index/<key>=<value>/items.parquet and
WORK/stats/<collection>.json. The build fails when a count does not add up.
"""
from __future__ import annotations

import calendar
import datetime as dt
import hashlib
import json
import math
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
import rasterio
import rasterio.windows
import stac_geoparquet.arrow as sga

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_batches import active, listing_etags, normalize  # noqa: E402

HTTPS = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com"
# Taylor Geospatial Engine's byte-for-byte copy of the CHMv2 tiles on Source Cooperative.
# It sends CORS headers, so browsers can read it; Meta's bucket does not. Listed by
# tools/list_upstream.py as chm-v2-tge.
TGE_V2 = "tge-labs/meta-chm-v2/chm/"
TGE_HTTPS = "https://data.source.coop"
PUBLIC = "https://data.source.coop/portolan-mirrors/meta-data-for-good"
COG = "image/tiff; application=geotiff; profile=cloud-optimized"
TIFF = "image/tiff; application=geotiff"
FILE_EXT = "https://stac-extensions.github.io/file/v2.1.0/schema.json"
PROJ_EXT = "https://stac-extensions.github.io/projection/v2.0.0/schema.json"

V1 = "forests/v1/alsgedi_global_v6_float/"
V1D = "forests/v1/alsgedi_global_v6_float_epsg4326_v3_10deg/"
V2 = "forests/v2/global/dinov3_global_chm_v2_ml3/"
V2M = "forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/"
V2P = "forests/v2/global/dinov3_global_chm_v2_ml3_10m_p95/"
HRSL_LAYERS = {  # bucket layer -> (collection id, CSV type, title)
    "hrsl_general": ("hrsl-general", "population", "total population"),
    "hrsl_men": ("hrsl-men", "men", "men"),
    "hrsl_women": ("hrsl-women", "women", "women"),
    "hrsl_children_under_five": ("hrsl-children-under-five", "children_under_five",
                                 "children under five"),
    "hrsl_youth_15_24": ("hrsl-youth-15-24", "youth_15_24", "youth aged 15 to 24"),
    "hrsl_elderly_60_plus": ("hrsl-elderly-60-plus", "elderly_60_plus",
                             "elderly people aged 60 and over"),
    "hrsl_women_of_reproductive_age_15_49": (
        "hrsl-women-of-reproductive-age-15-49", "women_of_reproductive_age_15_49",
        "women of reproductive age, 15 to 49"),
}
V1D_PARAMS = ["avg", "median", "p95", "stdev", "cover", "cover5m", "count", "count5m", "clouds"]


# ------------------------------------------------------------------ helpers

def listing(work: Path, name: str) -> dict[str, tuple[int, str, str]]:
    out = {}
    for line in (work / "listing" / f"{name}.tsv").read_text().splitlines():
        key, size, etag, lm = line.split("\t")
        out[key] = (int(size), etag, lm)
    return out


def checksum(etag: str, sha256: str | None = None) -> str | None:
    """A multihash: sha256 when we hashed the bytes, else md5 from a single-part ETag.

    The md5 code 0xd5 is the two-byte varint d5 01, then the length 0x10.
    """
    if sha256:
        return "1220" + sha256
    if "-" not in etag and len(etag) == 32:
        return "d50110" + etag
    return None


def file_fields(size: int, etag: str, sha256: str | None = None) -> dict:
    f = {"file:size": size}
    c = checksum(etag, sha256)
    if c:
        f["file:checksum"] = c
    return f


def fetch_upstream(work: Path, key: str, lst: dict) -> Path:
    """A small publisher file (a tile index or a VRT), cached at its listed ETag."""
    size, etag, _ = lst[key]
    path = work / "upstream" / key
    tag = path.with_name(path.name + ".etag")
    if not (path.exists() and tag.exists() and tag.read_text() == etag):
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{HTTPS}/{key}", path)
        if path.stat().st_size != size:
            raise SystemExit(f"{key}: downloaded {path.stat().st_size} bytes, listed {size}")
        tag.write_text(etag)
    return path


def tile_index(path: Path) -> dict[str, dict]:
    """quadkey -> GeoJSON polygon from a publisher tiles.geojson."""
    doc = json.loads(path.read_text())
    out = {}
    for f in doc["features"]:
        qk = str(f["properties"]["tile"])
        if qk in out:
            raise SystemExit(f"{path}: tile {qk} appears twice")
        out[qk] = f["geometry"]
    return out


def bbox_of(geom: dict) -> list[float]:
    pts = [p for ring in geom["coordinates"] for p in ring]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def box(b: list[float]) -> dict:
    x0, y0, x1, y1 = b
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


def iso_day(d: dt.date, end: bool = False) -> str:
    return f"{d.isoformat()}T23:59:59Z" if end else f"{d.isoformat()}T00:00:00Z"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def coll_link(path: str) -> list[dict]:
    return [{"rel": "collection", "href": f"{PUBLIC}/{path}/collection.json",
             "type": "application/json"}]


def write_partitions(items: list[dict], key: str, keyfn, out: Path, path: str,
                     cid: str) -> dict:
    """Write one STAC-GeoParquet file per partition value; return their stats."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        groups[keyfn(it)].append(it)
    parts = {}
    root = out / path / "index"
    # A partition that no longer has rows must not linger in the staging tree.
    if root.exists():
        import shutil
        shutil.rmtree(root)
    # One schema for every partition, inferred from all rows: a partition whose tiles
    # all lack an optional asset (a CHMv1 mask, say) would otherwise drop that field
    # or order the asset struct differently (portolan check PTL-DAT-014).
    for rows in groups.values():
        rows.sort(key=lambda r: r["id"])
    ordered = [r for _v, rows in sorted(groups.items()) for r in rows]
    full = sga.parse_stac_items_to_arrow(ordered).read_all()
    offset = 0
    for value, rows in sorted(groups.items()):
        dest = root / f"{key}={value}" / "items.parquet"
        dest.parent.mkdir(parents=True, exist_ok=True)
        table = full.slice(offset, len(rows))
        offset += len(rows)
        if table["id"].to_pylist() != [r["id"] for r in rows]:
            raise SystemExit(f"{dest}: rows out of order")
        sga.to_parquet(table, dest, compression="zstd")
        n = pq.read_metadata(dest).num_rows
        if n != len(rows):
            raise SystemExit(f"{dest}: wrote {n} rows, expected {len(rows)}")
        b = [min(r["bbox"][0] for r in rows), min(r["bbox"][1] for r in rows),
             max(r["bbox"][2] for r in rows), max(r["bbox"][3] for r in rows)]
        starts = [r["properties"].get("start_datetime") or r["properties"].get("datetime")
                  for r in rows]
        ends = [r["properties"].get("end_datetime") or r["properties"].get("datetime")
                for r in rows]
        parts[value] = {"rows": n, "bbox": b,
                        "start": min(s for s in starts if s), "end": max(e for e in ends if e),
                        "file_size": dest.stat().st_size, "file_checksum": "1220" + sha256_file(dest),
                        "data_bytes": sum(sum(a.get("file:size", 0) for k, a in r["assets"].items()
                                              if "data" in a["roles"]) for r in rows)}
    if sum(p["rows"] for p in parts.values()) != len(items):
        raise SystemExit(f"{cid}: partitions do not add up to {len(items)} rows")
    return parts


def summarize(cid: str, items: list[dict], parts: dict, extra: dict) -> dict:
    return {"id": cid, "items": len(items), "partitions": parts,
            "bbox": [min(p["bbox"][0] for p in parts.values()),
                     min(p["bbox"][1] for p in parts.values()),
                     max(p["bbox"][2] for p in parts.values()),
                     max(p["bbox"][3] for p in parts.values())],
            "start": min(p["start"] for p in parts.values()),
            "end": max(p["end"] for p in parts.values()),
            "data_bytes": sum(p["data_bytes"] for p in parts.values()),
            "index_bytes": sum(p["file_size"] for p in parts.values()), **extra}


# ------------------------------------------------------------------ CHMv1 dates

class V1Dates:
    """Per-tile first and last month from the CHMv1 acquisition-date raster.

    The raster (0.01 degree) holds (year - 2000) + month / 12, checked against
    the per-tile observation-date GeoJSON in docs/acquisition-date-check.md.
    """

    def __init__(self, path: Path):
        self.src = rasterio.open(path)
        self.data = self.src.read(1)
        # The whole raster's span: the dates of a tile the raster has no value for.
        self.full = self.span(list(self.src.bounds))

    @staticmethod
    def month(v: float) -> tuple[int, int]:
        m = int(round(v * 12))
        return 2000 + (m - 1) // 12, (m - 1) % 12 + 1

    def span(self, b: list[float]) -> tuple[str, str] | None:
        win = rasterio.windows.from_bounds(*b, transform=self.src.transform)
        # The pixels the tile touches: floor of the start, ceil of the exclusive end,
        # both from the unclipped window, then clipped to the raster.
        eps = 1e-9
        r0, c0 = math.floor(win.row_off + eps), math.floor(win.col_off + eps)
        r1 = math.ceil(win.row_off + win.height - eps)
        c1 = math.ceil(win.col_off + win.width - eps)
        h, w = self.data.shape
        r0, c0, r1, c1 = max(r0, 0), max(c0, 0), min(r1, h), min(c1, w)
        if r0 >= r1 or c0 >= c1:
            return None
        a = self.data[r0:r1, c0:c1]
        a = a[a > 0]
        if not a.size:
            return None
        (y0, m0), (y1, m1) = self.month(float(a.min())), self.month(float(a.max()))
        last = calendar.monthrange(y1, m1)[1]
        return (f"{y0:04d}-{m0:02d}-01T00:00:00Z", f"{y1:04d}-{m1:02d}-{last:02d}T23:59:59Z")


# ------------------------------------------------------------------ collections

def build_chm_v1(work: Path, out: Path) -> dict:
    lst = listing(work, "chm-v1")
    tiles = tile_index(fetch_upstream(work, V1 + "tiles.geojson", lst))
    dates = V1Dates(out / "canopy-height/chm-v1/acquisition-date.tif")
    path, cid = "canopy-height/chm-v1", "chm-v1"
    items, undated = [], 0
    for qk, geom in sorted(tiles.items()):
        k = f"{V1}chm/{qk}.tif"
        if k not in lst:
            raise SystemExit(f"{cid}: tiles.geojson lists {qk}, but {k} is missing")
        size, etag, lm = lst[k]
        b = bbox_of(geom)
        span = dates.span(b)
        props = {"title": f"CHMv1 tile {qk}", "quadkey": qk, "gsd": 1.19,
                 "proj:code": "EPSG:3857", "updated": lm}
        if span:
            props.update(datetime=None, start_datetime=span[0], end_datetime=span[1],
                         dated=True)
        else:
            undated += 1
            props.update(datetime=None, start_datetime=dates.full[0],
                         end_datetime=dates.full[1], dated=False)
        assets = {"chm": {"href": f"{HTTPS}/{k}", "type": TIFF, "roles": ["data"],
                          "title": "Canopy height, metres (Byte GeoTIFF, not cloud-optimized)",
                          **file_fields(size, etag)}}
        mk = f"{V1}msk/{qk}.tif.msk"
        if mk in lst:
            assets["mask"] = {"href": f"{HTTPS}/{mk}", "type": "image/tiff",
                              "roles": ["data-mask"],
                              "title": "Cloud-cover mask: false where the source image was cloudy",
                              **file_fields(*lst[mk][:2])}
        gk = f"{V1}metadata/{qk}.geojson"
        if gk in lst:
            assets["observation-dates"] = {
                "href": f"{HTTPS}/{gk}", "type": "application/geo+json", "roles": ["metadata"],
                "title": "Observation-date polygons (publisher GeoJSON)",
                **file_fields(*lst[gk][:2])}
        items.append({"type": "Feature", "stac_version": "1.1.0",
                      "stac_extensions": [FILE_EXT, PROJ_EXT], "id": qk, "collection": cid,
                      "geometry": geom, "bbox": b, "properties": props,
                      "links": coll_link(path), "assets": assets})
    parts = write_partitions(items, "qk", lambda r: r["id"][:2], out, path, cid)
    return summarize(cid, items, parts, {
        "undated": undated, "masks": sum("mask" in i["assets"] for i in items),
        "date_files": sum("observation-dates" in i["assets"] for i in items),
        "tiles_etag": lst[V1 + "tiles.geojson"][1]})


V2_SUMMARIES: Path | None = None  # set by --v2-summaries (tools/sync.py)


def load_v2_dates(work: Path) -> dict[str, dict]:
    """Per-tile date summaries: the merged file tools/sync.py passes with
    --v2-summaries, else each tile's active batch of a full build at the listed ETag."""
    if V2_SUMMARIES is not None:
        return {r["tile"]: normalize(r) for r in pq.read_table(V2_SUMMARIES).to_pylist()}
    etags = listing_etags(work / "listing" / "chm-v2.tsv", V2 + "metadata/")
    return active(work / "v2dates" / "parts", etags)[1]


def tge_problem(qk: str, meta: tuple, tge: dict) -> str | None:
    """Why the TGE copy of a CHMv2 tile cannot be linked, or None. It must exist, have
    Meta's size, and have Meta's MD5 wherever both ETags are plain MD5s."""
    k = f"{TGE_V2}{qk}.tif"
    if k not in tge:
        return f"{qk} is in Meta's bucket but not in TGE's copy ({k})"
    size, etag = tge[k][0], tge[k][1]
    if size != meta[0]:
        return f"{k} is {size} bytes, Meta's tile is {meta[0]}"
    if checksum(etag) and checksum(meta[1]) and etag != meta[1]:
        return f"{k} has MD5 {etag}, Meta's tile has {meta[1]}"
    return None


def tge_lag(work: Path) -> list[str]:
    """Every CHMv2 tile in Meta's listing whose TGE copy cannot be linked
    (tools/sync.py defers chm-v2 while this is non-empty)."""
    lst, tge = listing(work, "chm-v2"), listing(work, "chm-v2-tge")
    pre = f"{V2}chm/"
    return [x for k in sorted(lst) if k.startswith(pre) and k.endswith(".tif")
            and (x := tge_problem(k[len(pre):-4], lst[k], tge))]


def tge_copy(qk: str, meta: tuple, tge: dict) -> tuple[int, str]:
    """The size and ETag of the TGE copy of a CHMv2 tile; the build fails when it cannot
    be linked (tge_problem), so the index never links a missing or different copy."""
    problem = tge_problem(qk, meta, tge)
    if problem:
        raise SystemExit(f"chm-v2: {problem}")
    k = f"{TGE_V2}{qk}.tif"
    return tge[k][0], tge[k][1]


def build_chm_v2(work: Path, out: Path) -> dict:
    lst = listing(work, "chm-v2")
    tge = listing(work, "chm-v2-tge")
    tiles = tile_index(fetch_upstream(work, V2 + "tiles.geojson", lst))
    dates = load_v2_dates(work)
    path, cid = "canopy-height/chm-v2", "chm-v2"
    all_dates = [d for s in dates.values() for d in s["acq_dates"]]
    lo, hi = min(all_dates), max(all_dates)
    items, undated = [], 0
    for qk, geom in sorted(tiles.items()):
        k = f"{V2}chm/{qk}.tif"
        if k not in lst:
            raise SystemExit(f"{cid}: tiles.geojson lists {qk}, but {k} is missing")
        lm = lst[k][2]
        # The bytes are Meta's; the href is TGE's copy, and the checksum is from its ETag.
        size, etag = tge_copy(qk, lst[k], tge)
        props = {"title": f"CHMv2 tile {qk}", "quadkey": qk, "gsd": 1.19,
                 "proj:code": "EPSG:3857", "updated": lm, "datetime": None}
        assets = {"chm": {"href": f"{TGE_HTTPS}/{TGE_V2}{qk}.tif", "type": COG,
                          "roles": ["data"], "title": "Canopy height, metres (Byte COG)",
                          **file_fields(size, etag)}}
        gk = f"{V2}metadata/{qk}.geojson"
        s = dates.get(qk)
        if gk in lst:
            if not s or s["etag"] != lst[gk][1]:
                raise SystemExit(f"{cid}: {gk} is not converted at its listed ETag; "
                                 "run tools/convert_dates.py")
            assets["observation-dates"] = {
                "href": f"{HTTPS}/{gk}", "type": "application/geo+json", "roles": ["metadata"],
                "title": "Observation-date polygons (publisher GeoJSON)",
                **file_fields(lst[gk][0], lst[gk][1], s["file_sha256"])}
        if s and s["acq_dates"]:
            props.update(start_datetime=iso_day(s["first_date"]),
                         end_datetime=iso_day(s["last_date"], end=True),
                         acquisition_dates=[d.isoformat() for d in s["acq_dates"]],
                         acquisition_date_shares=[round(x, 4) for x in s["date_shares"]],
                         dated=True)
        else:
            undated += 1
            props.update(start_datetime=iso_day(lo), end_datetime=iso_day(hi, end=True),
                         acquisition_dates=[], acquisition_date_shares=[], dated=False)
        items.append({"type": "Feature", "stac_version": "1.1.0",
                      "stac_extensions": [FILE_EXT, PROJ_EXT], "id": qk, "collection": cid,
                      "geometry": geom, "bbox": bbox_of(geom), "properties": props,
                      "links": coll_link(path), "assets": assets})
    parts = write_partitions(items, "qk", lambda r: r["id"][:2], out, path, cid)
    return summarize(cid, items, parts, {
        "undated": undated, "date_files": sum("observation-dates" in i["assets"] for i in items),
        "md5_tiles": sum("file:checksum" in i["assets"]["chm"] for i in items),
        "date_bytes": sum(i["assets"]["observation-dates"]["file:size"] for i in items
                          if "observation-dates" in i["assets"]),
        "first_date": lo.isoformat(), "last_date": hi.isoformat(),
        "tiles_etag": lst[V2 + "tiles.geojson"][1]})


def build_chm_v2_10m(work: Path, out: Path) -> dict:
    mean, p95 = listing(work, "chm-v2-10m-mean"), listing(work, "chm-v2-10m-p95")
    tiles = tile_index(fetch_upstream(work, V2M + "tiles.geojson", mean))
    dates = load_v2_dates(work)
    all_dates = [d for s in dates.values() for d in s["acq_dates"]]
    lo, hi = min(all_dates), max(all_dates)
    by_parent = defaultdict(list)
    for qk, s in dates.items():
        if s["acq_dates"]:
            by_parent[qk[:7]].append(s)
    path, cid = "canopy-height/chm-v2-10m", "chm-v2-10m"
    items = []
    for qk, geom in sorted(tiles.items()):
        km, kp = f"{V2M}chm/{qk}.tif", f"{V2P}chm/{qk}.tif"
        if km not in mean or kp not in p95:
            raise SystemExit(f"{cid}: tile {qk} lacks its mean or p95 COG")
        kids = by_parent.get(qk, [])
        props = {"title": f"CHMv2 10 m tile {qk}", "quadkey": qk, "gsd": 9.55,
                 "proj:code": "EPSG:3857", "updated": max(mean[km][2], p95[kp][2]),
                 "datetime": None}
        if kids:
            props.update(start_datetime=iso_day(min(s["first_date"] for s in kids)),
                         end_datetime=iso_day(max(s["last_date"] for s in kids), end=True),
                         dated=True)
        else:
            props.update(start_datetime=iso_day(lo), end_datetime=iso_day(hi, end=True),
                         dated=False)
        assets = {
            "mean": {"href": f"{HTTPS}/{km}", "type": COG, "roles": ["data"],
                     "title": "Mean canopy height, metres (uint8 COG, nodata 255)",
                     **file_fields(*mean[km][:2])},
            "p95": {"href": f"{HTTPS}/{kp}", "type": COG, "roles": ["data"],
                    "title": "95th-percentile canopy height, metres (uint8 COG, nodata 255)",
                    **file_fields(*p95[kp][:2])}}
        items.append({"type": "Feature", "stac_version": "1.1.0",
                      "stac_extensions": [FILE_EXT, PROJ_EXT], "id": qk, "collection": cid,
                      "geometry": geom, "bbox": bbox_of(geom), "properties": props,
                      "links": coll_link(path), "assets": assets})
    parts = write_partitions(items, "qk", lambda r: r["id"][:2], out, path, cid)
    return summarize(cid, items, parts, {"tiles_etag": mean[V2M + "tiles.geojson"][1],
                                         "undated": sum(1 for i in items
                                                        if i["id"] not in by_parent)})


def build_chm_v1_downsampled(work: Path, out: Path) -> dict:
    lst = listing(work, "chm-v1-downsampled")
    dates = V1Dates(out / "canopy-height/chm-v1/acquisition-date.tif")
    path, cid = "canopy-height/chm-v1-downsampled", "chm-v1-downsampled"
    tiles: dict[tuple, dict] = defaultdict(dict)
    pat = re.compile(r"meta_chm_lat=(-?[\d.]+)_lon=(-?[\d.]+)_(\w+)\.tif$")
    for k in lst:
        m = pat.search(k)
        if m:
            tiles[(float(m.group(1)), float(m.group(2)))][m.group(3)] = k
    titles = {"avg": "Mean canopy height, cm", "median": "Median canopy height, cm",
              "p95": "95th-percentile canopy height, cm",
              "stdev": "Standard deviation of canopy height, cm",
              "cover": "Fraction of the cell with canopy over 1 m",
              "cover5m": "Fraction of the cell with canopy over 5 m",
              "count": "Count of canopy segments over 1 m",
              "count5m": "Count of canopy segments over 5 m",
              "clouds": "Binary cloud mask"}
    items = []
    for (lat, lon), params in sorted(tiles.items()):
        if set(params) != set(V1D_PARAMS):
            raise SystemExit(f"{cid}: tile lat={lat} lon={lon} has {sorted(params)}")
        # A few files are named and georeferenced at 180 to 190 east; their
        # footprint is written as the same ground, 180 to 170 west.
        west = lon - 360 if lon >= 180 else lon
        b = [west, lat - 10, west + 10, lat]
        iid = f"lat{int(lat):+03d}_lon{int(lon):+04d}"
        span = dates.span(b)
        dated = span is not None
        span = span or dates.full
        props = {"title": f"CHMv1 1/4000 degree tile, {abs(int(lat))}°{'N' if lat >= 0 else 'S'} "
                          f"{abs(int(lon))}°{'E' if lon >= 0 else 'W'} (top-left corner)",
                 "lat_tile": lat, "lon_left": lon, "proj:code": "EPSG:4326",
                 "datetime": None, "start_datetime": span[0], "end_datetime": span[1],
                 "dated": dated, "updated": max(lst[k][2] for k in params.values())}
        assets = {p: {"href": f"{HTTPS}/{params[p]}", "type": TIFF, "roles": ["data"],
                      "title": f"{titles[p]} (uint16 GeoTIFF, nodata 65535, not cloud-optimized)",
                      **file_fields(*lst[params[p]][:2])} for p in V1D_PARAMS}
        items.append({"type": "Feature", "stac_version": "1.1.0",
                      "stac_extensions": [FILE_EXT, PROJ_EXT], "id": iid, "collection": cid,
                      "geometry": box(b), "bbox": b, "properties": props,
                      "links": coll_link(path), "assets": assets})
    parts = write_partitions(items, "lat_top", lambda r: f"{int(r['properties']['lat_tile'])}",
                             out, path, cid)
    return summarize(cid, items, parts, {
        "undated": sum(1 for i in items if not i["properties"]["dated"])})


def vrt_sources(vrt: Path) -> list[tuple[str, list[float]]]:
    """(relative file, bbox) for each ComplexSource of a publisher VRT."""
    text = vrt.read_text()
    gt = [float(x) for x in re.search(r"<GeoTransform>([^<]+)</GeoTransform>", text)
          .group(1).split(",")]
    out = []
    for src in re.findall(r"<ComplexSource>(.*?)</ComplexSource>", text, re.S):
        name = re.search(r"<SourceFilename[^>]*>([^<]+)<", src).group(1)
        d = {k: float(v) for k, v in re.findall(r'(\w+)="([-\d.e]+)"',
                                                 re.search(r"<DstRect[^>]*/>", src).group(0))}
        x0 = gt[0] + d["xOff"] * gt[1]
        y0 = gt[3] + d["yOff"] * gt[5]
        x1 = x0 + d["xSize"] * gt[1]
        y1 = y0 + d["ySize"] * gt[5]
        out.append((name, [round(x0, 7), round(y1, 7), round(x1, 7), round(y0, 7)]))
    return out


def load_sha(work: Path) -> dict[str, tuple[str, str]]:
    out = {}
    path = work / "hrsl" / "sha256.tsv"
    for line in path.read_text().splitlines():
        key, etag, _size, sha = line.split("\t")
        out[key] = (etag, sha)
    return out


def build_hrsl(work: Path, out: Path, layer: str) -> dict:
    cid, csvtype, title = HRSL_LAYERS[layer]
    lst, csvs = listing(work, "hrsl"), listing(work, "hrsl-csv")
    sha = load_sha(work)
    vkey = f"hrsl-cogs/{layer}/{layer}-latest.vrt"
    vrt = fetch_upstream(work, vkey, lst)
    path = f"population-density/{cid}"
    items = []
    pat = re.compile(r"cog_globallat_(-?\d+)_lon_(-?\d+)_\w+-v(1\.[\d.]+)\.tif$")
    for name, b in vrt_sources(vrt):
        k = f"hrsl-cogs/{layer}/{name}"
        if k not in lst:
            raise SystemExit(f"{cid}: the VRT lists {name}, which the bucket lacks")
        size, etag, lm = lst[k]
        h = sha.get(k)
        if not h or h[0] != etag:
            raise SystemExit(f"{cid}: {k} is not hashed at its listed ETag; "
                             "run tools/hash_objects.py")
        m = pat.search(name)
        lat, lon, ver = int(m.group(1)), int(m.group(2)), m.group(3)
        iid = f"lat{lat:+03d}_lon{lon:+04d}"
        props = {"title": f"HRSL {title}, tile lat {lat} lon {lon}, v{ver}",
                 "hrsl:version": ver, "lat_tile": lat, "lon_tile": lon,
                 "proj:code": "EPSG:4326", "datetime": lm, "updated": lm}
        assets = {"data": {"href": f"{HTTPS}/{k}", "type": COG, "roles": ["data"],
                           "title": f"People per 1 arc-second cell, {title} (Float64 COG, nodata NaN)",
                           **file_fields(size, etag, h[1])}}
        ck = f"demographic_csvs/{csvtype}/{csvtype}_lat_{lat}_lon_{lon}.csv"
        if ck in csvs:
            assets["csv"] = {"href": f"{HTTPS}/{ck}", "type": "text/csv", "roles": ["data"],
                             "title": "The same cells as latitude, longitude, count (CSV, 2023)",
                             **file_fields(*csvs[ck][:2])}
        # The edge tiles' pixel grid starts half a pixel west of 180 W; the footprint
        # is clamped to the valid longitude range.
        b = [max(b[0], -180.0), max(b[1], -90.0), min(b[2], 180.0), min(b[3], 90.0)]
        items.append({"type": "Feature", "stac_version": "1.1.0",
                      "stac_extensions": [FILE_EXT, PROJ_EXT], "id": iid, "collection": cid,
                      "geometry": box(b), "bbox": b, "properties": props,
                      "links": coll_link(path), "assets": assets})
    ids = [i["id"] for i in items]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"{cid}: the VRT lists one 10-degree tile twice")
    parts = write_partitions(items, "lat_south", lambda r: str(r["properties"]["lat_tile"]),
                             out, path, cid)
    versions = defaultdict(int)
    for i in items:
        versions[i["properties"]["hrsl:version"]] += 1
    vsize, vetag, vlm = lst[vkey]
    return summarize(cid, items, parts, {
        "layer": layer, "versions": dict(sorted(versions.items())),
        "csv_assets": sum("csv" in i["assets"] for i in items),
        "vrt": {"key": vkey, "size": vsize, "etag": vetag, "updated": vlm,
                "sha256": sha.get(vkey, (None, None))[1]}})


BUILDERS = {"chm-v1": build_chm_v1, "chm-v2": build_chm_v2, "chm-v2-10m": build_chm_v2_10m,
            "chm-v1-downsampled": build_chm_v1_downsampled}
for _layer, (_cid, *_rest) in HRSL_LAYERS.items():
    BUILDERS[_cid] = (lambda layer: lambda w, o: build_hrsl(w, o, layer))(_layer)


def main() -> None:
    global V2_SUMMARIES
    args = sys.argv[1:]
    for a in [x for x in args if x.startswith("--v2-summaries=")]:
        V2_SUMMARIES = Path(a.split("=", 1)[1])
        args.remove(a)
    work, out = Path(args[0]), Path(args[1])
    names = args[2:] or list(BUILDERS)
    (work / "stats").mkdir(exist_ok=True)
    for name in names:
        s = BUILDERS[name](work, out)
        s["built"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (work / "stats" / f"{name}.json").write_text(json.dumps(s, indent=1, default=str) + "\n")
        print(f"{name}: {s['items']} rows in {len(s['partitions'])} partitions, "
              f"{s['index_bytes'] / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
