#!/usr/bin/env python3
"""Generate every STAC JSON file, style, README.md and AGENTS.md under catalog/.

Inputs: tools/stats/*.json (counts and file facts measured by the build
tools, see AGENTS.md) and the text in tools/catalog_text.py. Nothing under
catalog/ is written by hand. Run it twice: the second run changes nothing.

    python3 tools/make_catalog.py
"""
from __future__ import annotations

import hashlib
import json
import posixpath
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog_text as T  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STATS = ROOT / "tools" / "stats"
SLUG = "meta-data-for-good"

EXT = {
    "portolan": "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json",
    "contacts": "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
    "table": "https://stac-extensions.github.io/table/v1.2.0/schema.json",
    "partition": "https://schemas.portolan-sdi.org/incubating/partition/v1.0.0/schema.json",
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "proj": "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "web-map-links": "https://stac-extensions.github.io/web-map-links/v1.3.0/schema.json",
    "render": "https://stac-extensions.github.io/render/v2.0.0/schema.json",
}
PARQUET = "application/vnd.apache.parquet"
STYLE = "application/vnd.mapbox.style+json"
PMTILES = "application/vnd.pmtiles"
COG = "image/tiff; application=geotiff; profile=cloud-optimized"
JSONT = "application/json"
BASEMAP = {"type": "raster", "tileSize": 256,
           "attribution": "Esri, HERE, Garmin, (c) OpenStreetMap contributors",
           "tiles": ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/"
                     "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"]}

HEIGHT_LEGEND = "0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25 and 25 m and more"
POP_LEGEND = ("under 10, 10-25, 25-50, 50-100, 100-250, 250-500, 500-1,000, 1,000-2,500 "
              "and 2,500 and more people per km²")
# Undated tiles have no first_year in the footprint tiles: drawn grey.
# A top-level step (so the browser can build a legend), with 0 for undated tiles.
YEAR_STEPS = ["step", ["coalesce", ["get", "first_year"], 0], "#bdbdbd", 1, "#fde0c5",
              2010, "#c6dbef", 2015, "#9ecae1", 2017, "#6baed6", 2018, "#3182bd", 2019,
              "#08519c", 2020, "#08306b"]
YEAR_LEGEND = ("before 2010, 2010-2014, 2015-2016, 2017, 2018, 2019, and 2020 or later, "
               "with grey for tiles with no observation date")


def load(name: str) -> dict:
    return json.loads((STATS / f"{name}.json").read_text())


ASSETS = load("assets")  # size, sha256 and raster facts of every hosted file


def n(x: int) -> str:
    return f"{x:,}"


def tb(x: int) -> str:
    return f"{x / 1e12:.1f} TB" if x >= 1e12 else f"{x / 1e9:.0f} GB"


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def file_info(path: Path) -> dict:
    data = path.read_bytes()
    return {"file:size": len(data), "file:checksum": "1220" + hashlib.sha256(data).hexdigest()}


def hosted(rel: str) -> dict:
    """file:size and file:checksum of a hosted data file, from tools/stats/assets.json."""
    a = ASSETS[rel]
    return {"file:size": a["size"], "file:checksum": "1220" + a["sha256"]}


def browser(path: str) -> str:
    return T.BROWSER + f"{T.PUBLIC}/{path}".removeprefix("https://")


def nav_links(path: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(path), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": T.REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{T.REPO}/issues", "type": "text/html",
         "title": "Issue tracker"},
        {"rel": "about", "href": T.ABOUT, "type": "text/html",
         "title": "Hosting page on Source Cooperative"},
    ]


def nav_line(path: str) -> str:
    return (f"[Open in data browser]({browser(path)}) · [Source repository]({T.REPO}) · "
            f"[Report a problem]({T.REPO}/issues) · [Hosting repository]({T.ABOUT})")


def doc_links(kind: str) -> list[dict]:
    return [{"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": f"{kind} README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": f"{kind} agent guide"}]


LICENSE_LINK = {"rel": "license", "href": T.LICENSE_URL, "type": "text/html",
                "title": "Creative Commons Attribution 4.0 International"}
CONTACTS = [{"name": "Portolan Mirrors", "organization": "Portolan Mirrors",
             "emails": [{"value": T.CONTACT}],
             "links": [{"rel": "about", "href": T.ABOUT, "type": "text/html"}],
             "roles": ["host", "maintainer"]}]
HOST = {"name": "Portolan Mirrors", "roles": ["host"], "url": T.ABOUT, "email": T.CONTACT,
        "description": "Maintains this catalog: the tile indexes, overviews, conversions, "
                       "STAC metadata and documentation."}
META = {"name": "Data for Good at Meta", "url": T.DFG}


def bbox_poly(b: list[float]) -> dict:
    x0, y0, x1, y1 = b
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


def raster_style(name: str, desc: str, cog_href: str, attribution: str) -> dict:
    return {"version": 8, "name": name,
            "metadata": {"portolan:description": desc + " Needs maplibre-cog-protocol for "
                         "cog:// sources."},
            "sources": {"basemap": BASEMAP,
                        "overview": {"type": "raster", "tileSize": 256,
                                     "url": f"cog://{cog_href}", "attribution": attribution}},
            "layers": [{"id": "basemap", "type": "raster", "source": "basemap"},
                       {"id": "overview", "type": "raster", "source": "overview",
                        "paint": {"raster-resampling": "nearest"}}]}


def vector_style(name: str, desc: str, attribution: str, color, pmtiles: str = "tiles.pmtiles",
                 layer: str = "tiles", opacity: float = 0.75) -> dict:
    return {"version": 8, "name": name, "metadata": {"portolan:description": desc},
            "sources": {"basemap": BASEMAP,
                        "data": {"type": "vector", "url": f"pmtiles://../{pmtiles}",
                                 "attribution": attribution}},
            "layers": [{"id": "basemap", "type": "raster", "source": "basemap"},
                       {"id": layer, "type": "fill", "source": "data", "source-layer": layer,
                        "paint": {"fill-color": color, "fill-opacity": opacity,
                                  "fill-outline-color": "rgba(0,0,0,0.25)"}}]}


# =========================================================== collection specs
#
# Each tiled collection: an index of the publisher's tiles (STAC-GeoParquet,
# Hive-partitioned), one STAC item per partition, a hosted overview COG, the
# tile footprints as PMTiles, styles, and a thumbnail.

COMMON_COLS = [
    ("type", "string", "STAC object type, `Feature`."),
    ("stac_version", "string", "`1.1.0`."),
    ("stac_extensions", "list<string>", "The file and projection extensions."),
    ("id", "string", "The tile's id, unique in the collection: the quadkey where the "
     "publisher names tiles by quadkey (the CHM tiles, not chm-v1-downsampled), else "
     "`lat<±NN>_lon<±NNN>` from the latitude and longitude in the file name."),
    ("geometry", "geometry", "The tile footprint, a polygon in OGC:CRS84 longitude and latitude."),
    ("bbox", "struct<xmin, ymin, xmax, ymax>", "Bounding box of `geometry`, in degrees. Filter "
     "on it to skip row groups."),
    ("collection", "string", "The collection id."),
    ("links", "list<struct>", "One `collection` link to this collection's JSON."),
    ("title", "string", "A readable name for the tile."),
    ("datetime", "timestamp", "Null in this collection except where stated; the dates are in "
     "`start_datetime` and `end_datetime`."),
    ("start_datetime", "timestamp", "Start of the dates the tile covers, UTC."),
    ("end_datetime", "timestamp", "End of the dates the tile covers, UTC."),
    ("updated", "timestamp", "When the publisher last wrote the tile's main file (the S3 "
     "LastModified time of the object), UTC."),
    ("proj:code", "string", "CRS of the linked rasters."),
]
DATED_COL = ("dated", "boolean", "True where the tile has its own observation dates. False "
             "where it has none, and `start_datetime` and `end_datetime` hold the "
             "collection's whole span.")
QK_COL = ("quadkey", "string", "The tile's Web Mercator quadkey, the publisher's file name. Its "
          "length is the zoom level.")
GSD_COL = ("gsd", "double", "Pixel size of the linked rasters in metres (Web Mercator metres).")


def cols(*extra) -> list[tuple]:
    return COMMON_COLS + list(extra)


CHM_ATTR = "Meta and WRI, CC BY 4.0. Source imagery © 2016 Maxar (CHMv1) and Vantor (CHMv2)"
HRSL_ATTR = "Meta and CIESIN, HRSL, CC BY 4.0. Source imagery © 2016 Maxar"
GRID_ATTR = "Data for Good at Meta, electrical distribution grid maps, CC BY 4.0"


def v1_dates_note(s: dict) -> str:
    return (f"The dates come from the publisher's acquisition-date raster "
            f"(`acquisition-date.tif`): the first and last month the raster holds inside the "
            f"tile's bounding box. {n(s['undated'])} tiles fall where the raster holds no "
            f"value, and carry the raster's full span instead.")


def colls() -> dict[str, dict]:
    v1, v2, v10, v1d = load("chm-v1"), load("chm-v2"), load("chm-v2-10m"), load("chm-v1-downsampled")
    dates = load("chm-v2-dates")
    out = {}
    out["chm-v2"] = {
        "group": "canopy-height", "stats": v2, "key": "qk", "pid": lambda v: f"qk-{v}",
        "ptitle": lambda v: f"Tiles with quadkeys starting {v}",
        "title": "Canopy height v2 (CHMv2), global, 1 m",
        "short": "CHMv2 tiles",
        "where": "Taylor Geospatial Engine Labs' copy on Source Cooperative",
        "summary": (f"{n(v2['items'])} canopy height COGs at about 1.2 m, quadkey zoom 10, "
                    f"{tb(v2['data_bytes'])}, with per-tile observation dates"),
        "desc": (f"An index of the {n(v2['items'])} tiles of Meta and WRI's [global canopy "
                 f"height map, version 2]({T.REG_V2}) (CHMv2), released in 2026. Each tile is a "
                 "Web Mercator quadkey tile at zoom 10, a Byte cloud-optimized GeoTIFF of canopy "
                 "height in metres at about 1.19 m per pixel. The rows link the COGs in Taylor "
                 "Geospatial Engine Labs' copy on Source Cooperative, which browsers can read "
                 "(same file names and sizes as Meta's), and the publisher's per-tile "
                 "observation-date GeoJSON in Meta's AWS bucket, and give each tile's "
                 "satellite image dates. This catalog also converts "
                 "the observation-date polygons to GeoParquet. The index is split into Hive "
                 "partitions by the first two digits of the quadkey. Read [AGENTS.md](AGENTS.md) "
                 "for the queries."),
        "keywords": ["canopy height", "forest", "vegetation structure", "CHMv2", "DINOv3",
                     "COG", "GeoParquet"],
        "columns": cols(QK_COL, GSD_COL, DATED_COL, (
            "acquisition_dates", "list<string>", "The distinct `acq_date` values in the tile's "
            "observation-date GeoJSON, sorted, as ISO dates. Empty for a tile with no such file."),
            ("acquisition_date_shares", "list<double>", "For each date in `acquisition_dates`, "
             "its share of the tile's observation-date polygon area (planar degrees weighted by "
             "the cosine of latitude), rounded to 4 places."),
            ("assets", "struct", "`chm`: the canopy height COG (Byte, metres), in TGE's "
             "copy on Source Cooperative. `observation-dates`: the publisher's GeoJSON of observation-date polygons. Each "
             "has `href`, `type`, `roles`, `title`, `file:size`, and `file:checksum` where it is "
             "known (see the README).")),
        "interval": [v2["start"], v2["end"]],
        "via": (T.REG_V2, "CHMv2 on the Registry of Open Data on AWS"),
        "extra_links": [
            {"rel": "via", "href": T.V2_ORIGINAL, "type": "application/xml",
             "title": "Meta's original copy of the tiles, s3://dataforgood-fb-data (no CORS)"},
            {"rel": "related", "href": T.TGE_README, "type": "text/markdown",
             "title": "Taylor Geospatial Engine Labs' copy of the tiles, which the rows link"}],
        "providers": providers("canopy-height", tge=True),
        "cite": (T.V2_PAPER, "CHMv2: Improvements in Global Canopy Height Mapping using DINOv3"),
        "related": [(T.REG_YAML_V2, "The registry entry, with the licence and citation"),
                    (T.V2_CODE, "DINOv3 code and the CHMv2 notebooks"),
                    (T.GEE_APP, "Meta and WRI's canopy height viewer on Earth Engine")],
        "overview": "canopy-height/chm-v2-10m/overview-mean.tif",
        "overview_title": "Overview: mean canopy height at about 1.2 km, built by this mirror",
        "overview_desc": ("The CHMv2 10 m mean tiles, each averaged to 256 px from its "
                          "internal overviews, in EPSG:3857, then binned to colours: "
                          f"{HEIGHT_LEGEND}. Alpha 0 where no tile exists. A picture for maps."),
        "styles": [
            ("canopy-height", "Mean canopy height", "raster",
             f"Mean canopy height from the overview, in bins of {HEIGHT_LEGEND}."),
            ("first-image-year", "Year of the earliest source image", "tiles",
             f"Tile footprints coloured by the year of the tile's earliest observation date: "
             f"{YEAR_LEGEND}."),
        ],
        "extra_assets": {
            "tiles": ("tiles.parquet", PARQUET, ["metadata"],
                      "Tile footprints (GeoParquet, from the publisher's tiles.geojson)",
                      "The publisher's tile index converted with no change to any value: one "
                      "polygon per quadkey tile, column `tile`."),
            "tiles-geojson": (f"{T.UP}/forests/v2/global/dinov3_global_chm_v2_ml3/tiles.geojson",
                              "application/geo+json", ["source"],
                              "Tile footprints, the publisher's tiles.geojson",
                              "The source of tiles.parquet, in Meta's bucket (no CORS)."),
        },
        "partition_assets": {
            "dates": (lambda v: f"../dates/qk={v}/acquisition-dates.parquet", PARQUET, ["data"],
                      lambda v: f"Observation-date polygons, quadkeys {v} (GeoParquet)",
                      "One row per observation-date polygon of the tiles in this partition: "
                      "`tile`, `acq_date`, `geometry` (simplified, see the README), `bbox`.",
                      lambda v: dates.get(v)),
        },
        "thumb": (-60, -5, 50),
    }
    out["chm-v2-10m"] = {
        "group": "canopy-height", "stats": v10, "key": "qk", "pid": lambda v: f"qk-{v}",
        "ptitle": lambda v: f"Tiles with quadkeys starting {v}",
        "title": "Canopy height v2 (CHMv2), 10 m mean and 95th percentile",
        "short": "CHMv2 10 m tiles",
        "summary": (f"{n(v10['items'])} quadkey zoom-7 tiles, each a mean and a p95 COG at "
                    f"about 9.6 m, {tb(v10['data_bytes'])}"),
        "desc": (f"An index of Meta's 10 m derivative of [CHMv2]({T.REG_V2}): "
                 f"{n(v10['items'])} Web Mercator quadkey tiles at zoom 7, each with two uint8 "
                 "cloud-optimized GeoTIFFs of canopy height in metres at about 9.55 m per pixel, "
                 "the mean and the 95th percentile of the 1 m map. Meta made them from the "
                 "1 m tiles' internal overviews. The rows link the COGs where they sit in "
                 "Meta's AWS bucket. Read [AGENTS.md](AGENTS.md) for the queries."),
        "keywords": ["canopy height", "forest", "CHMv2", "10 m", "COG", "GeoParquet"],
        "columns": cols(QK_COL, GSD_COL, DATED_COL, (
            "assets", "struct", "`mean` and `p95`: the two COGs (uint8, metres, nodata 255), "
            "with `href`, `type`, `roles`, `title`, `file:size` and, where known, "
            "`file:checksum`.")),
        "interval": [v10["start"], v10["end"]],
        "via": (T.REG_V2, "CHMv2 on the Registry of Open Data on AWS"),
        "cite": (T.V2_PAPER, "CHMv2: Improvements in Global Canopy Height Mapping using DINOv3"),
        "related": [(T.V2_10M_README, "The publisher's README for the 10 m derivative")],
        "overview": "canopy-height/chm-v2-10m/overview-mean.tif",
        "overview_title": "Overview: mean canopy height at about 1.2 km, built by this mirror",
        "overview_desc": ("The 10 m mean tiles, each averaged to 256 px from its internal "
                          f"overviews, in EPSG:3857, binned to colours: {HEIGHT_LEGEND}."),
        "overview2": ("canopy-height/chm-v2-10m/overview-p95.tif",
                      "Overview: 95th-percentile canopy height at about 1.2 km",
                      "The 10 m p95 tiles, each averaged to 256 px from its internal overviews, "
                      f"binned to colours: {HEIGHT_LEGEND}."),
        "styles": [
            ("mean", "Mean canopy height", "raster",
             f"The 10 m mean, from the overview, in bins of {HEIGHT_LEGEND}."),
            ("p95", "95th-percentile canopy height", "raster2",
             f"The 10 m p95, from the second overview, in bins of {HEIGHT_LEGEND}."),
            ("first-image-year", "Year of the earliest source image", "tiles",
             f"Tile footprints coloured by the earliest observation year of the 1 m tiles "
             f"inside: {YEAR_LEGEND}."),
        ],
        "extra_assets": {
            "tiles": ("tiles.parquet", PARQUET, ["metadata"],
                      "Tile footprints (GeoParquet, from the publisher's tiles.geojson)",
                      "The publisher's tile index converted with no change to any value: "
                      "`tile`, `source_children` (the 1 m tiles mosaicked into it), `url`."),
            "readme": (T.V2_10M_README, "text/markdown", ["metadata"],
                       "The publisher's README for the 10 m derivative",
                       "How Meta derived the 10 m mean and p95 tiles from CHMv2, in Meta's "
                       "bucket."),
        },
        "thumb": (20, 0, 60),
    }
    out["chm-v1"] = {
        "group": "canopy-height", "stats": v1, "key": "qk", "pid": lambda v: f"qk-{v}",
        "ptitle": lambda v: f"Tiles with quadkeys starting {v}",
        "title": "Canopy height v1 (CHMv1), global, 1 m",
        "short": "CHMv1 tiles",
        "summary": (f"{n(v1['items'])} canopy height GeoTIFFs at about 1.2 m, quadkey zoom 9, "
                    f"{tb(v1['data_bytes'])}, with cloud masks and observation dates"),
        "desc": (f"An index of the {n(v1['items'])} tiles of Meta and WRI's [global canopy "
                 f"height map, version 1]({T.REG_V1}) (CHMv1), released in 2024. Each tile is a "
                 "Web Mercator quadkey tile at zoom 9, a Byte GeoTIFF of canopy height in metres "
                 "at about 1.19 m per pixel. These GeoTIFFs are not cloud-optimized: they are "
                 "stripped, with no internal overviews. The rows link each tile, its cloud-cover "
                 "mask and its observation-date GeoJSON where they sit in Meta's AWS bucket. "
                 "The collection also hosts the publisher's acquisition-date raster as a COG. "
                 "Read [AGENTS.md](AGENTS.md) for the queries."),
        "keywords": ["canopy height", "forest", "vegetation structure", "CHMv1", "DINOv2",
                     "GeoTIFF", "GeoParquet"],
        "columns": cols(QK_COL, GSD_COL, DATED_COL, (
            "assets", "struct", "`chm`: the canopy height GeoTIFF (Byte, metres). `mask`: the "
            "cloud-cover mask, where one exists. `observation-dates`: the publisher's GeoJSON of "
            "observation-date polygons, where one exists. Each has `href`, `type`, `roles`, "
            "`title`, `file:size` and, where known, `file:checksum`.")),
        "interval": [v1["start"], v1["end"]],
        "via": (T.REG_V1, "CHMv1 on the Registry of Open Data on AWS"),
        "cite": (T.V1_PAPER, "Very high resolution canopy height maps from RGB imagery (RSE 2024)"),
        "related": [(T.REG_YAML_V1, "The registry entry, with the licence and citation"),
                    (T.V1_README, "The publisher's readme.txt for CHMv1"),
                    (T.V1_CODE, "Model code: HighResCanopyHeight")],
        "overview": "canopy-height/chm-v1/overview.tif",
        "overview_title": "Overview: 95th-percentile canopy height at 1/100 degree, built by this mirror",
        "overview_desc": ("The publisher's 1/4000 degree p95 tiles, averaged to 1/100 degree in "
                          f"EPSG:4326, binned to colours: {HEIGHT_LEGEND}."),
        "styles": [
            ("canopy-height", "95th-percentile canopy height", "raster",
             f"From the overview, in bins of {HEIGHT_LEGEND}."),
            ("first-image-year", "Year of the earliest source image", "tiles",
             f"Tile footprints coloured by the first year the acquisition-date raster holds "
             f"inside the tile: {YEAR_LEGEND}."),
        ],
        "extra_assets": {
            "acquisition-date": ("acquisition-date.tif", COG, ["data"],
                                 "Source image date, 1/100 degree (COG, converted by this mirror)",
                                 "The publisher's CHM_acquisition_date.tif rewritten as a COG "
                                 "(ZSTD, the same Float32 values, nodata 0). A value is "
                                 "(year - 2000) + month / 12, so 19.5 is June 2019 and 20.0 is "
                                 "December 2019; see the README for the check."),
            "acquisition-date-source": (
                f"{T.UP}/forests/v1/alsgedi_global_v6_float/CHM_acquisition_date.tif",
                "image/tiff; application=geotiff", ["source"],
                "Source image date, the publisher's stripped GeoTIFF",
                "The source of acquisition-date.tif, in Meta's bucket (no CORS)."),
            "tiles": ("tiles.parquet", PARQUET, ["metadata"],
                      "Tile footprints (GeoParquet, from the publisher's tiles.geojson)",
                      "The publisher's tile index converted with no change to any value: one "
                      "polygon per quadkey tile, column `tile`."),
            "tiles-geojson": (f"{T.UP}/forests/v1/alsgedi_global_v6_float/tiles.geojson",
                              "application/geo+json", ["source"],
                              "Tile footprints, the publisher's tiles.geojson",
                              "The source of tiles.parquet, in Meta's bucket (no CORS)."),
        },
        "thumb": (110, 0, 40),
    }
    out["chm-v1-downsampled"] = {
        "group": "canopy-height", "stats": v1d, "key": "lat_top",
        "pid": lambda v: f"lat-{abs(int(v))}{'n' if int(v) >= 0 else 's'}",
        "ptitle": lambda v: (f"Tiles whose top edge is {abs(int(v))}°{'N' if int(v) >= 0 else 'S'}"),
        "title": "Canopy height v1 (CHMv1), 1/4000 degree statistics",
        "short": "CHMv1 downsampled tiles",
        "summary": (f"{n(v1d['items'])} 10-degree tiles, each with eight statistics of the 1 m map and a cloud mask "
                    f"at 1/4000 degree, {tb(v1d['data_bytes'])}"),
        "desc": (f"An index of Meta's downsampled CHMv1 products: {n(v1d['items'])} tiles of 10 "
                 "by 10 degrees in EPSG:4326, each with nine uint16 GeoTIFFs at 1/4000 degree "
                 "(about 28 m): the mean, median, 95th percentile and standard deviation of "
                 "canopy height in centimetres, the share and the count of canopy over 1 m and "
                 "over 5 m, and a cloud mask. The GeoTIFFs are not cloud-optimized. The rows "
                 "link them where they sit in Meta's AWS bucket. Read [AGENTS.md](AGENTS.md) for "
                 "the queries."),
        "keywords": ["canopy height", "canopy cover", "forest", "CHMv1", "GeoTIFF", "GeoParquet"],
        "columns": cols(DATED_COL,
            ("lat_tile", "double", "Latitude of the tile's top edge, from the file name. The "
             "partition key `lat_top` is the same value as an integer, in the path only."),
            ("lon_left", "double", "Longitude of the tile's left edge as the file name gives it. "
             "Seven tiles say 180; their footprint is written as 180 to 170 W."),
            ("assets", "struct", "One asset per statistic: `avg`, `median`, `p95`, `stdev` (cm), "
             "`cover`, `cover5m`, `count`, `count5m` and `clouds`. Each has `href`, `type`, "
             "`roles`, `title` and `file:size`.")),
        "interval": [v1d["start"], v1d["end"]],
        "via": (T.REG_V1, "CHMv1 on the Registry of Open Data on AWS"),
        "cite": (T.V1_PAPER, "Very high resolution canopy height maps from RGB imagery (RSE 2024)"),
        "related": [(T.V1_README, "The publisher's readme.txt, which describes these products")],
        "overview": "canopy-height/chm-v1/overview.tif",
        "overview_title": "Overview: 95th-percentile canopy height at 1/100 degree, built by this mirror",
        "overview_desc": ("These tiles' p95 band, averaged to 1/100 degree, binned to colours: "
                          f"{HEIGHT_LEGEND}."),
        "styles": [("canopy-height", "95th-percentile canopy height", "raster",
                    f"From the overview, in bins of {HEIGHT_LEGEND}."),
                   ("first-image-year", "Year of the earliest source image", "tiles",
                    f"Tile footprints coloured by the first year in the acquisition-date "
                    f"raster: {YEAR_LEGEND}.")],
        "extra_assets": {},
        "thumb": (-100, 45, 60),
    }
    for layer, (cid, csvtype, what) in HRSL.items():
        s = load(cid)
        out[cid] = {
            "group": "population-density", "stats": s, "key": "lat_south",
            "pid": lambda v: f"lat-{abs(int(v))}{'n' if int(v) >= 0 else 's'}",
            "ptitle": lambda v: (f"Tiles whose south edge is "
                                 f"{abs(int(v))}°{'N' if int(v) >= 0 else 'S'}"),
            "title": f"High Resolution Settlement Layer: {what}",
            "short": f"HRSL {what}",
            "summary": (f"{n(s['items'])} 10-degree COGs of {what} per 1 arc-second cell, "
                        f"with a CSV of the same cells: {tb(s['data_bytes'])} of COGs and CSVs"),
            "desc": (f"The estimated number of {COUNTED.get(what, what)} in each 1 arc-second cell (about 30 m) "
                     f"where imagery shows buildings: the {n(s['items'])} newest Float64 COG "
                     f"tiles of this [HRSL]({T.REG_HRSL}) layer by Meta and CIESIN, as "
                     f"`{layer}-latest.vrt` lists them, linked in Meta's AWS bucket with their "
                     "CSVs. "
                     "Read [AGENTS.md](AGENTS.md) for the queries."),
            "keywords": ["population", "demographics", "settlements", "HRSL", "COG",
                         "GeoParquet", what],
            "columns": [c for c in COMMON_COLS
                        if c[0] not in ("datetime", "start_datetime", "end_datetime")] + [
                ("datetime", "timestamp", "When Meta released the tile's file (its S3 "
                 "LastModified time). The population reference year is not given per file."),
                ("hrsl:version", "string", "The HRSL release of the tile, from the file name: "
                 "`1.1`, or `1.5.<n>` for the 1.5 updates."),
                ("lat_tile", "int", "The latitude in the file name: the south edge of the "
                 "10-degree cell, before the publisher's trim to the data."),
                ("lon_tile", "int", "The longitude in the file name: the west edge of the "
                 "10-degree cell."),
                ("assets", "struct", "`data`: the COG (Float64, people per cell, nodata NaN). "
                 "`csv`: the same cells as `latitude,longitude,<count>` rows, released in March "
                 "2023, where one exists. Each has `href`, `type`, `roles`, `title`, `file:size` "
                 "and `file:checksum` (sha256 of the COG, md5 of the CSV where known).")],
            "interval": [s["start"], s["end"]],
            "via": (T.REG_HRSL, "HRSL on the Registry of Open Data on AWS"),
            "cite": (T.HRSL_METHOD, "Meta's HRSL methodology page"),
            "related": [(T.REG_YAML_HRSL, "The registry entry, with the licence and citation"),
                        (T.HRSL_RSS, "The publisher's release feed for the HRSL COGs"),
                        (T.REL_WORLDPOP, "WorldPop on H3, in the Portolan registry"),
                        (T.REL_GHSL, "GHSL, in the Portolan registry")],
            "overview": f"population-density/{cid}/overview.tif",
            "overview_title": f"Overview: {what} per km² at 32 arc-seconds, built by this mirror",
            "overview_desc": ("Each tile's 1/32 internal overview, which the publisher built by "
                              "summing, divided by the cell area, binned to colours: "
                              f"{POP_LEGEND}. Alpha 0 where no one is mapped."),
            "styles": [("density", f"{what.capitalize()} per km²", "raster",
                        f"From the overview, in bins of {POP_LEGEND}."),
                       ("release", "HRSL release of each tile", "release",
                        "Tile footprints coloured by release: 1.1 (2021) or a 1.5 update "
                        "(2021 to 2023).")],
            "extra_assets": {
                "vrt": (f"{T.UP}/hrsl-cogs/{layer}/{layer}-latest.vrt", "application/xml",
                        ["data"], "The publisher's -latest.vrt mosaic of these tiles (GDAL VRT)",
                        "Open it with GDAL to read every tile as one raster; it references the "
                        "COGs by relative path."),
            },
            "thumb": HRSL_THUMBS[cid],
            "layer": layer, "csvtype": csvtype, "what": what,
        }
    return out


# Thumbnail frames (centre lon, lat, width in degrees): a different area per layer, so
# the cards differ.
HRSL_THUMBS = {"hrsl-general": (80, 22, 40), "hrsl-men": (6, 7, 8), "hrsl-women": (36.5, -0.5, 8),
               "hrsl-children-under-five": (90, 24, 8), "hrsl-youth-15-24": (-99, 19.5, 8),
               "hrsl-elderly-60-plus": (12, 45, 25),
               "hrsl-women-of-reproductive-age-15-49": (38.5, 9, 10)}
HRSL = {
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
GROUPS = {
    "canopy-height": {
        "title": "Canopy height (Meta and WRI)",
        "children": ["chm-v2", "chm-v2-10m", "chm-v1", "chm-v1-downsampled"],
        "desc": ("Meta and the World Resources Institute's global canopy height maps at about "
                 f"1 m: [version 2]({T.REG_V2}) (CHMv2, 2026), its 10 m derivative, [version 1]"
                 f"({T.REG_V1}) (CHMv1, 2024) and CHMv1's 1/4000 degree statistics. The tiles "
                 "stay in Meta's AWS bucket, except the CHMv2 COGs, which are linked in Taylor "
                 "Geospatial Engine Labs' copy on Source Cooperative; each collection indexes "
                 "them as STAC-GeoParquet and adds an overview and styles. Read [AGENTS.md](AGENTS.md) to choose a version."),
    },
    "population-density": {
        "title": "Population density, HRSL (Meta and CIESIN)",
        "children": [v[0] for v in HRSL.values()],
        "desc": (f"The [High Resolution Settlement Layer]({T.REG_HRSL}) (HRSL) by Meta and "
                 "CIESIN: people per 1 arc-second cell (about 30 m) where buildings are, in "
                 "seven layers: total population, men, women, children under five, youth aged "
                 "15 to 24, elderly people aged 60 and over, and women aged 15 to 49. Each layer "
                 "is a collection indexing the publisher's latest COG tiles. Read "
                 "[AGENTS.md](AGENTS.md) to choose a layer."),
    },
    "electrical-grid": {
        "title": "Electrical distribution grid maps, six African countries",
        "children": ["grid-cells", "grid-rasters"],
        "desc": (f"Meta's [modelled medium-voltage electrical distribution grid]({T.HDX}) for "
                 "Côte d'Ivoire, the Democratic Republic of the Congo, Malawi, Nigeria, Uganda "
                 "and Zambia, released in 2019 on HDX. This catalog converts the CSVs to "
                 "GeoParquet and PMTiles and the GeoTIFFs to COGs. Read [AGENTS.md](AGENTS.md) "
                 "for the queries."),
    },
}


# =========================================================== tiled collections

def partition_url(cid_path: str, key: str, v: str, name: str = "items.parquet") -> str:
    return f"{T.S3}/{cid_path}/index/{key}={v}/{name}"


def make_tiled(cid: str, c: dict) -> dict:
    s, key = c["stats"], c["key"]
    path = f"{c['group']}/{cid}"
    cdir = CATALOG / path
    glob = f"{T.S3}/{path}/index/{key}=*/items.parquet"
    # Partition items.
    keep = {c["pid"](v) for v in s["partitions"]}
    for f in sorted(cdir.glob("*/*.json")):
        if f.parent.name not in keep and f.stem == f.parent.name and f.parent.name != "styles":
            f.unlink()
            if not any(f.parent.iterdir()):
                f.parent.rmdir()
    item_links = []
    for v, p in sorted(s["partitions"].items(), key=lambda kv: kv[0]):
        iid = c["pid"](v)
        assets = {"data": {"href": f"../index/{key}={v}/items.parquet", "type": PARQUET,
                           "roles": ["data"],
                           "title": f"Tile index partition {key}={v} (STAC-GeoParquet)",
                           "description": f"One row per tile, {n(p['rows'])} rows, with the "
                                          "tile's footprint, dates and the links to its files.",
                           "file:size": p["file_size"], "file:checksum": p["file_checksum"]}}
        for akey, (href, typ, roles, title, desc, facts) in c.get("partition_assets", {}).items():
            fx = facts(v)
            if fx is None:
                continue  # no such file for this partition (all its tiles undated)
            assets[akey] = {"href": href(v), "type": typ, "roles": roles, "title": title(v),
                            "description": desc, "file:size": fx["file_size"],
                            "file:checksum": fx["file_checksum"]}
        where = c.get("where", "the publisher's bucket")
        item = {
            "type": "Feature", "stac_version": "1.1.0",
            "stac_extensions": [EXT["file"], EXT["table"]],
            "id": iid, "collection": cid, "bbox": p["bbox"], "geometry": bbox_poly(p["bbox"]),
            "properties": {
                "title": c["ptitle"](v),
                "description": (f"Index partition `{key}={v}` of {c['short']}: {n(p['rows'])} "
                                f"tiles, linking {tb(p['data_bytes'])} of data in "
                                f"{where}."),
                "datetime": None, "start_datetime": p["start"], "end_datetime": p["end"],
                "table:row_count": p["rows"], "table:primary_geometry": "geometry",
            },
            "links": [{"rel": "root", "href": "../../../catalog.json", "type": JSONT},
                      {"rel": "parent", "href": "../collection.json", "type": JSONT},
                      {"rel": "collection", "href": "../collection.json", "type": JSONT}],
            "assets": assets,
        }
        write_json(cdir / iid / f"{iid}.json", item)
        item_links.append({"rel": "item", "href": f"./{iid}/{iid}.json",
                           "type": "application/geo+json", "title": c["ptitle"](v)})
    return finish_collection(cid, c, path, item_links, glob)


def overview_asset(rel_from: str, rel: str, title: str, desc: str, interval: list) -> dict:
    a = ASSETS[rel]
    href = posixpath.relpath(rel, rel_from)
    href = href if href.startswith("../") else f"./{href}"
    return {"href": href, "type": COG, "roles": ["overview", "visual"], "title": title,
            "description": desc, "start_datetime": interval[0], "end_datetime": interval[1],
            "proj:code": a["crs"], "proj:shape": a["shape"], "proj:transform": a["transform"],
            "data_type": "uint8",
            "bands": [{"name": b} for b in ("red", "green", "blue", "alpha")],
            "file:size": a["size"], "file:checksum": "1220" + a["sha256"]}


def finish_collection(cid: str, c: dict, path: str, item_links: list, glob: str | None) -> dict:
    s = c["stats"]
    cdir = CATALOG / path
    attribution = (HRSL_ATTR if c["group"] == "population-density" else
                   GRID_ATTR if c["group"] == "electrical-grid" else CHM_ATTR)
    assets: dict = {}
    thumb = cdir / "thumbnail.png"
    if thumb.exists():
        assets["thumbnail"] = {"href": "./thumbnail.png", "type": "image/png",
                               "roles": ["thumbnail"], "title": f"{c['short']}: default style",
                               "description": "The default style over a basemap, framed on "
                                              "an area with data.", **file_info(thumb)}
    if "overview" in c:
        assets["overview"] = overview_asset(path, c["overview"], c["overview_title"],
                                            c["overview_desc"], c["interval"])
    if "overview2" in c:
        rel, title, desc = c["overview2"]
        assets["overview-p95"] = overview_asset(path, rel, title, desc, c["interval"])
    pm_rel = f"{path}/{c.get('pmtiles', 'tiles.pmtiles')}"
    if pm_rel in ASSETS:
        assets["tiles-pmtiles"] = {"href": f"./{Path(pm_rel).name}", "type": PMTILES,
                                   "roles": ["visual"], "title": c.get(
                                       "pmtiles_title", "Tile footprints (PMTiles)"),
                                   "description": c.get("pmtiles_desc",
                                                        "Vector tiles of the footprints, layer "
                                                        "`tiles`, with the fields the styles "
                                                        "read."),
                                   **hosted(pm_rel)}
    for akey, (href, typ, roles, title, desc) in c.get("extra_assets", {}).items():
        a = {"href": href if "://" in href else f"./{href}", "type": typ, "roles": roles,
             "title": title}
        if desc:
            a["description"] = desc
        rel = f"{path}/{href}"
        if "://" not in href:
            a.update(hosted(rel))
        elif href in UPSTREAM:
            a.update(UPSTREAM[href])
        assets[akey] = a
    # Styles.
    (cdir / "styles").mkdir(parents=True, exist_ok=True)
    for i, (skey, title, kind, desc) in enumerate(c["styles"]):
        if kind == "raster":
            body = raster_style(title, desc, f"{T.PUBLIC}/{c['overview']}", attribution)
        elif kind == "raster2":
            body = raster_style(title, desc, f"{T.PUBLIC}/{c['overview2'][0]}", attribution)
        elif kind == "tiles":
            body = vector_style(title, desc, attribution, YEAR_STEPS)
        elif kind == "release":
            body = vector_style(title, desc, attribution,
                                ["match", ["get", "release"], "1.1", "#9ecae1", "1.5", "#e6550d",
                                 "#bdbdbd"])
        else:
            body = c["style_body"](skey, title, desc, attribution)
        write_json(cdir / "styles" / f"{skey}.json", body)
        assets[f"style-{skey}"] = {"href": f"./styles/{skey}.json", "type": STYLE,
                                   "roles": ["style", "default"] if i == 0 else ["style"],
                                   "title": title, "description": desc,
                                   **file_info(cdir / "styles" / f"{skey}.json")}
    links = [
        {"rel": "root", "href": "../../catalog.json", "type": JSONT},
        {"rel": "parent", "href": "../catalog.json", "type": JSONT},
        {"rel": "self", "href": f"{T.PUBLIC}/{path}/collection.json", "type": JSONT},
        *doc_links("Collection"),
        {"rel": "via", "href": c["via"][0], "type": "text/html" if not c["via"][0].endswith(
            (".md", ".txt")) else "text/plain", "title": c["via"][1]},
        LICENSE_LINK,
        {"rel": "cite-as", "href": c["cite"][0], "type": "text/html", "title": c["cite"][1]},
        *[{"rel": "related", "href": h, "type": "application/json" if h.endswith(".json")
           else "text/xml" if h.endswith(".xml") else "text/plain" if h.endswith(".txt")
           else "text/markdown" if h.endswith(".md")
           else "text/html", "title": t} for h, t in c.get("related", [])],
    ]
    if pm_rel in ASSETS:
        links.append({"rel": "pmtiles", "href": f"./{Path(pm_rel).name}", "type": PMTILES,
                      "title": c.get("pmtiles_title", "Tile footprints"),
                      "pmtiles:layers": [c.get("pmtiles_layer", "tiles")]})
    links += c.get("extra_links", [])
    links += nav_links(f"{path}/collection.json", c["title"])
    links += item_links
    coll = {
        "type": "Collection", "stac_version": "1.1.0",
        "stac_extensions": [EXT["portolan"], EXT["table"], EXT["file"], EXT["contacts"],
                            EXT["proj"]] + ([EXT["partition"]] if glob else []) +
                           ([EXT["web-map-links"]] if pm_rel in ASSETS else []),
        "id": cid, "title": c["title"], "description": c["desc"], "license": "CC-BY-4.0",
        "keywords": c["keywords"], "providers": c.get("providers", providers(c["group"])),
        "contacts": CONTACTS, "attribution": attribution,
        "extent": {"spatial": {"bbox": [s["bbox"]]},
                   "temporal": {"interval": [c["interval"]]}},
        "updated": SYNCED[c["group"]],
    }
    if glob:
        coll.update({
            "partition:scheme": "hive", "partition:strategy": "attribute",
            "partition:keys": [{"name": c["key"], "type": "string",
                                "description": KEY_DESC[c["key"]]}],
            "partition:file_count": len(s["partitions"]), "partition:glob": glob,
            "table:row_count": s["items"], "table:primary_geometry": "geometry",
            "table:columns": [{"name": a, "type": b, "description": d} for a, b, d in c["columns"]],
            "item_assets": {"data": {"type": PARQUET, "roles": ["data"],
                                     "title": "Tile index partition (STAC-GeoParquet)"}},
        })
    coll.update(c.get("collection_extra", {}))
    coll["assets"] = assets
    coll["links"] = links
    write_json(cdir / "collection.json", coll)
    return coll


KEY_DESC = {
    "qk": "The first two digits of the tile's quadkey, in the path only, not in the files.",
    "lat_top": "The latitude of the tiles' top edge, in the path only.",
    "lat_south": "The latitude in the tile file names (the cell's south edge), in the path only.",
}


# The spec allows one host, the maintainer of this catalog, so TGE's copy is credited
# as a processor.
TGE = {"name": "Taylor Geospatial Engine Labs", "roles": ["processor"], "url": T.TGE_PAGE,
       "description": "Copied the CHMv2 tiles to Source Cooperative, where browsers "
                      "can read them; the index rows link that copy."}


def providers(group: str, tge: bool = False) -> list[dict]:
    if group == "canopy-height":
        return [{**META, "roles": ["producer", "licensor"],
                 "description": "Built the canopy height model and maps with WRI, and "
                                "publishes the tiles on the Registry of Open Data on AWS."},
                {"name": "World Resources Institute", "roles": ["producer"],
                 "url": "https://www.wri.org/",
                 "description": "Co-produced the canopy height maps with Meta."},
                *([TGE] if tge else []), HOST]
    if group == "population-density":
        return [{**META, "roles": ["producer", "licensor"],
                 "description": "Built the settlement model and the population layers, and "
                                "publishes the COGs on the Registry of Open Data on AWS."},
                {"name": "Center for International Earth Science Information Network (CIESIN), "
                         "Columbia University", "roles": ["producer"],
                 "url": "https://www.ciesin.columbia.edu/",
                 "description": "Co-produced HRSL; its census-based population counts are "
                                "the totals the layers allocate."},
                HOST]
    return [{**META, "roles": ["producer", "licensor"],
             "description": "Produced the grid model output and published it on the "
                            "Humanitarian Data Exchange (HDX), as Facebook, in 2019."},
            HOST]


# =========================================================== electrical grid

def make_grid() -> dict[str, dict]:
    g = load("grid")
    cells, rasters = g["cells"], g["rasters"]
    start, end = "2019-01-24T00:00:00Z", "2019-03-19T23:59:59Z"
    countries = rasters["countries"]
    names = {v["iso"]: v["name"] for v in countries.values()}
    colors = {"CIV": "#e6550d", "COD": "#756bb1", "MWI": "#31a354", "NGA": "#3182bd",
              "UGA": "#d6616b", "ZMB": "#8c6d31"}
    match = ["match", ["get", "country"]]
    for iso, col in colors.items():
        match += [iso, col]
    match.append("#999999")
    out = {}
    out["grid-cells"] = {
        "group": "electrical-grid", "stats": {"bbox": cells["bbox"]},
        "title": "Electrical distribution grid cells, six African countries (2019)",
        "short": "Grid cells",
        "summary": f"{n(cells['rows'])} zoom-15 cells (about 1.2 km) on a modelled grid line",
        "desc": (f"Meta's modelled medium-voltage electrical distribution grid for six African "
                 f"countries, from the six CSVs on [HDX]({T.HDX}): {n(cells['rows'])} cells "
                 "where the model places a grid line. Each CSV row is the centre of a Bing "
                 "Maps tile at zoom 15 (about 1.2 km at the equator); this GeoParquet holds that "
                 "tile as a polygon, with its quadkey and country. One item per country holds the "
                 "same rows for that country. Read [AGENTS.md](AGENTS.md) for the queries."),
        "keywords": ["electricity", "power grid", "medium voltage", "energy access", "Africa",
                     "GeoParquet", "PMTiles"],
        "interval": [start, end],
        "via": (T.HDX, "Electrical Distribution Grid Maps on HDX"),
        "cite": (T.GRID_CODE, "The model code, many-to-many-dijkstra"),
        "related": [(T.GRIDFINDER, "Gridfinder, the World Bank's global successor"),
                    (T.GEE_GRID, "The GEE community catalog entry")],
        "pmtiles": "grid-cells.pmtiles", "pmtiles_layer": "grid_cells",
        "pmtiles_title": "Grid cells (PMTiles)",
        "pmtiles_desc": "Vector tiles of the cells, layer `grid_cells`, zooms 0 to 12, with "
                        "`country`, `quadkey` and `grid`.",
        "styles": [("cells", "Modelled grid cells", "custom",
                    "Every cell in one red (#d62728), as in the thumbnail."),
                   ("country", "Grid cells by country", "custom",
                    "Each cell coloured by country: " + ", ".join(
                        f"{names[i]} ({i})" for i in colors) + ".")],
        "style_body": lambda k, t, d, a: vector_style(
            t, d, a, "#d62728" if k == "cells" else match, "grid-cells.pmtiles", "grid_cells",
            0.85),
        "extra_assets": {
            "data": ("grid-cells.parquet", PARQUET, ["data"],
                     "Grid cells (GeoParquet, converted by this mirror)",
                     "One row per CSV row: `country` (ISO 3166-1 alpha-3), `country_name`, "
                     "`quadkey` (zoom 15), `grid` (1 in every row), `geometry` (the tile "
                     "polygon), `bbox`."),
            "items": ("items.parquet", PARQUET, ["collection-mirror"],
                      "Item index (STAC-GeoParquet)",
                      "One row per country item, derived from the item JSON."),
        },
        "collection_extra": {
            "table:row_count": cells["rows"], "table:primary_geometry": "geometry",
            "table:columns": [
                {"name": "country", "type": "string",
                 "description": "ISO 3166-1 alpha-3 code of the CSV's country."},
                {"name": "country_name", "type": "string", "description": "Country name."},
                {"name": "quadkey", "type": "string",
                 "description": "Bing Maps quadkey of the zoom-15 tile, 15 digits."},
                {"name": "grid", "type": "int64",
                 "description": "The CSV's `Electrical Distribution Grid` value, 1 in every row."},
                {"name": "geometry", "type": "geometry",
                 "description": "The zoom-15 tile as a polygon, OGC:CRS84."},
                {"name": "bbox", "type": "struct<xmin, ymin, xmax, ymax>",
                 "description": "Bounding box covering column."}]},
        "overview": "electrical-grid/grid-rasters/overview.tif",
        "overview_title": "Overview: grid cells at 1/90 degree, built by this mirror",
        "overview_desc": "The six rasters on one 1/90 degree grid, red where a cell has a "
                         "modelled grid line.",
        "thumb": (6.5, 6.5, 4),
    }
    out["grid-rasters"] = {
        "group": "electrical-grid", "stats": {"bbox": rasters["overview"]["bbox"]},
        "title": "Electrical distribution grid rasters, six African countries (2019)",
        "short": "Grid rasters",
        "summary": "Six country rasters of the modelled grid, as COGs",
        "desc": (f"The six zipped GeoTIFFs of Meta's modelled electrical distribution grid on "
                 f"[HDX]({T.HDX}), one item per country, rewritten as cloud-optimized "
                 "GeoTIFFs. A cell is 1 where the model places a medium-voltage line and nodata "
                 "elsewhere. Read [AGENTS.md](AGENTS.md) for the queries."),
        "keywords": ["electricity", "power grid", "medium voltage", "Africa", "COG"],
        "interval": [start, end],
        "via": (T.HDX, "Electrical Distribution Grid Maps on HDX"),
        "cite": (T.GRID_CODE, "The model code, many-to-many-dijkstra"),
        "related": [(T.GRIDFINDER, "Gridfinder, the World Bank's global successor")],
        "overview": "electrical-grid/grid-rasters/overview.tif",
        "overview_title": "Overview: grid cells at 1/90 degree, built by this mirror",
        "overview_desc": "The six rasters on one 1/90 degree grid, red where a cell has a "
                         "modelled grid line.",
        "styles": [("grid", "Modelled grid cells", "raster",
                    "The overview: red where a cell has a modelled grid line.")],
        "extra_assets": {"items": ("items.parquet", PARQUET, ["collection-mirror"],
                                   "Item index (STAC-GeoParquet)",
                                   "One row per country item, derived from the item JSON.")},
        "thumb": (-4.5, 6.0, 3),
    }
    return out


def GRID_ORDER(countries: dict):
    stems = {"cote-divoire": "cote_divoire", "dr-congo": "democratic_republic_of_congo",
             "malawi": "malawi", "nigeria": "nigeria", "uganda": "uganda", "zambia": "zambia"}
    for cid in sorted(countries):
        yield stems[cid], cid, countries[cid]


def make_grid_items(coll: str, c: dict) -> list[dict]:
    links = []
    for cid, item in grid_items(coll, c):
        write_json(CATALOG / "electrical-grid" / coll / cid / f"{cid}.json", item)
        links.append({"rel": "item", "href": f"./{cid}/{cid}.json",
                      "type": "application/geo+json", "title": item["properties"]["title"]})
    return links


def grid_items(coll: str, c: dict) -> list[tuple[str, dict]]:
    """The six country items of grid-cells or grid-rasters, also indexed by
    tools/build_grid_index.py."""
    return grid_cell_items(c) if coll == "grid-cells" else grid_raster_items(c)


def grid_cell_items(c: dict) -> list[tuple[str, dict]]:
    g = load("grid")
    path = "electrical-grid/grid-cells"
    out = []
    for stem, cid, v in GRID_ORDER(g["rasters"]["countries"]):
        f = g["cells"]["files"][cid]
        b = list(f["bbox"])
        src = g["resources"][stem]["csv"]
        item = {
            "type": "Feature", "stac_version": "1.1.0",
            "stac_extensions": [EXT["file"], EXT["table"]],
            "id": cid, "collection": "grid-cells", "bbox": b, "geometry": bbox_poly(b),
            "properties": {
                "title": f"{v['name']}: modelled electrical distribution grid cells",
                "datetime": None, "start_datetime": c["interval"][0],
                "end_datetime": c["interval"][1], "country": v["iso"],
                "table:row_count": f["rows"], "table:primary_geometry": "geometry",
            },
            "links": [{"rel": "root", "href": "../../../catalog.json", "type": JSONT},
                      {"rel": "parent", "href": "../collection.json", "type": JSONT},
                      {"rel": "collection", "href": "../collection.json", "type": JSONT}],
            "assets": {
                "data": {"href": f"./{cid}.parquet", "type": PARQUET, "roles": ["data"],
                         "title": f"{v['name']}: grid cells (GeoParquet, converted by this "
                                  "mirror)",
                         "description": f"{n(f['rows'])} rows, the same columns as "
                                        "grid-cells.parquet.",
                         **hosted(f"{path}/{cid}/{cid}.parquet")},
                "source": {"href": src["url"], "type": "text/csv", "roles": ["source"],
                           "title": f"{v['name']}: the CSV on HDX",
                           "description": "The source of the GeoParquet, as HDX serves it.",
                           "file:size": src["size"], "file:checksum": "1220" + src["sha256"]},
            },
        }
        out.append((cid, item))
    return out


def grid_raster_items(c: dict) -> list[tuple[str, dict]]:
    g = load("grid")
    path = "electrical-grid/grid-rasters"
    out = []
    for stem, cid, v in GRID_ORDER(g["rasters"]["countries"]):
        rel = f"{path}/{cid}/{cid}.tif"
        src = g["resources"][stem]["tif-zip"]
        b = list(v["bbox"])
        item = {
            "type": "Feature", "stac_version": "1.1.0",
            "stac_extensions": [EXT["file"], EXT["proj"], EXT["render"]],
            "id": cid, "collection": "grid-rasters", "bbox": b, "geometry": bbox_poly(b),
            "properties": {
                "title": f"{v['name']}: modelled electrical distribution grid",
                "datetime": None, "start_datetime": c["interval"][0],
                "end_datetime": c["interval"][1], "country": v["iso"],
                "proj:code": "EPSG:4326", "proj:shape": v["shape"],
                "proj:transform": v["transform"],
                # The cells hold 1 or nodata. Draw the 1s in the overview's
                # red (#d62728), so the item page matches the collection map.
                "renders": {"grid": {"title": "Cells on a modelled grid line, in red",
                                     "assets": ["data"],
                                     "colormap": {"1": [214, 39, 40, 255]},
                                     "nodata": v["nodata"]}},
            },
            "links": [{"rel": "root", "href": "../../../catalog.json", "type": JSONT},
                      {"rel": "parent", "href": "../collection.json", "type": JSONT},
                      {"rel": "collection", "href": "../collection.json", "type": JSONT}],
            "assets": {
                "data": {"href": f"./{cid}.tif", "type": COG, "roles": ["data"],
                         "title": f"{v['name']}: grid cells (COG, converted by this mirror)",
                         "description": f"{n(v['cells'])} cells of 1 (a modelled grid line); "
                                        "nodata -9999. Float32, as in the source.",
                         "nodata": v["nodata"], "data_type": "float32",
                         **hosted(rel)},
                "source": {"href": src["url"], "type": "application/zip", "roles": ["source"],
                           "title": f"{v['name']}: the zipped GeoTIFF on HDX",
                           "description": "The source of the COG, as HDX serves it.",
                           "file:size": src["size"], "file:checksum": "1220" + src["sha256"]},
            },
        }
        out.append((cid, item))
    return out


# =========================================================== documents

def readme_text(desc: str) -> str:
    return desc.split(" Read [AGENTS.md](AGENTS.md)")[0]


def coll_readme(cid: str, c: dict, coll: dict) -> str:
    path = f"{c['group']}/{cid}"
    body = SECTIONS[cid](cid, c) if cid in SECTIONS else SECTIONS[c["group"]](cid, c)
    styles = "\n".join(f"- **{t}** (`styles/{k}.json`{', default' if i == 0 else ''}): {d}"
                       for i, (k, t, _kind, d) in enumerate(c["styles"]))
    return f"""# {c['title']}

{nav_line(f'{path}/collection.json')}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

{readme_text(c['desc'])}

{body}

## Styles

{styles}
{columns_table(c)}
## License

CC BY 4.0. Attribute as "{coll['attribution']}". {OWN_CITE[c['group']](cid)}
The [{GROUPS[c['group']]['title']}](../README.md) README covers {PARENT_COVERS[c['group']]}.
Contact: {T.CONTACT}.
"""


PARENT_COVERS = {
    "canopy-height": "the index layout, the columns every collection shares, and the full citations",
    "population-density": ("the index layout, the columns every layer shares, the releases, "
                           "and the full citation"),
    "electrical-grid": "the HDX methodology, the suitable uses and the full citation",
}


def shared_cols(gid: str, cs: dict) -> list[tuple]:
    """The index columns every tiled collection of a group has, with the same text."""
    lists = [cs[c]["columns"] for c in GROUPS[gid]["children"] if "columns" in cs[c]]
    if not lists:
        return []
    common = set(lists[0]).intersection(*map(set, lists[1:]))
    return [x for x in lists[0] if x in common]


SHARED: dict[str, list[tuple]] = {}  # group -> its shared columns, set in main()


def col_rows(cols_: list[tuple]) -> str:
    rows = ["| Column | Type | Description |", "|---|---|---|"]
    for name, typ, desc in cols_:
        rows.append(f"| `{name}` | `{typ}` | {desc.replace('|', '\\|')} |")
    return "\n".join(rows)


def columns_table(c: dict) -> str:
    """This collection's own index columns; the shared ones are in the group README."""
    if "columns" not in c:
        return ""
    own = [x for x in c["columns"] if x not in SHARED.get(c["group"], [])]
    if not own:
        return ""
    return f"\n## Columns of this index\n\nBesides the shared columns:\n\n{col_rows(own)}\n"


def browser_note(gid: str) -> str:
    if gid == "electrical-grid":
        return ("This catalog hosts the converted files itself, with CORS, so a web browser "
                "can read them.")
    return ("The publisher's bucket sends no CORS headers, so a web browser cannot read its "
            "files. The styles draw the overview COGs and the footprint tiles this catalog "
            "hosts.")


OWN_CITE = {
    "canopy-height": lambda cid: ("Cite " + (f"[CHMv2]({T.V2_PAPER})" if cid.startswith("chm-v2")
                                             else f"[CHMv1]({T.V1_ARXIV})") + "."),
    "population-density": lambda cid: f"Cite HRSL as the [AWS registry entry]({T.REG_YAML_HRSL}) asks.",
    "electrical-grid": lambda cid: f"Cite the [HDX dataset]({T.HDX}).",
}


def cite_block(*lines: str) -> str:
    return "\n".join(f"> {x}\n>" for x in lines).rstrip(">\n") + "\n"


CITES = {
    "canopy-height": (f"The AWS registry entries ask for these citations:\n\n"
                      f"> {T.CITE_V2}\n\n> {T.CITE_V1}\n\nThe papers:\n\n> {T.PAPER_V2}\n\n"
                      f"> {T.PAPER_V1}\n"),
    "population-density": (f"The [AWS registry entry]({T.REG_YAML_HRSL}) asks for this "
                           f"citation:\n\n> {T.CITE_HRSL}\n"),
    "electrical-grid": (f"Cite the HDX dataset, [Electrical Distribution Grid Maps]({T.HDX}), "
                        f"by Data for Good at Meta (published as Facebook), and the model code "
                        f"at [many-to-many-dijkstra]({T.GRID_CODE}).\n"),
}


def files_line(c: dict) -> str:
    s = c["stats"]
    rows = ["| Partition | Tiles | Index file |", "|---|---:|---|"]
    path = f"{c['group']}/{c['id']}"
    for v, p in sorted(s["partitions"].items()):
        rows.append(f"| `{c['key']}={v}` | {n(p['rows'])} | "
                    f"[items.parquet]({T.PUBLIC}/{path}/index/{c['key']}={v}/items.parquet) |")
    return "\n".join(rows)


def checksum_note(c: dict) -> str:
    if c["id"] == "chm-v2":
        s = c["stats"]
        return ("The observation-date GeoJSON files carry a sha256 multihash (`1220...`): this "
                "mirror read each one in full to convert it. Each COG has `file:size` from the "
                "bucket listing of TGE's copy, which matches Meta's for every tile. "
                f"`file:checksum` is an MD5 multihash (`d50110...`) for the {n(s['md5_tiles'])} "
                "tiles whose ETag in TGE's copy is a plain MD5, and is absent for the other "
                f"{n(s['items'] - s['md5_tiles'])}, whose ETag is multipart. Where both "
                "copies have a plain-MD5 ETag, the build checks that they are equal.")
    return ("Each linked COG or GeoTIFF has `file:size` from the publisher's bucket listing. "
            "`file:checksum` is an MD5 multihash (`d50110...`) where the object's S3 ETag is a "
            "plain MD5, and is absent where the ETag is multipart, because the bucket is in "
            "us-east-1 and this mirror did not read terabytes across regions to hash them.")


def sec_chm_v2(cid: str, c: dict) -> str:
    s = c["stats"]
    d = load("chm-v2-dates")
    nd = sum(p["rows"] for p in d.values())
    return f"""## What the data shows

The [CHMv2 paper]({T.V2_PAPER}) says: "{T.V2_ABSTRACT}" Each pixel is a predicted canopy
height in metres (Byte). The [AWS registry entry]({T.REG_V2}) credits the source imagery
to Vantor.

Every tile has a footprint in the publisher's `tiles.geojson` and a COG in Meta's bucket
({n(s['items'])} of each). {n(s['date_files'])} tiles also have an observation-date GeoJSON;
the other {n(s['undated'])} carry the full date span of the collection,
{s['first_date']} to {s['last_date']}, and an empty `acquisition_dates` list.

## Where the COGs are

Meta's bucket (`s3://dataforgood-fb-data`) sends no CORS headers, so browsers cannot read
it. The `chm` hrefs point at [Taylor Geospatial Engine Labs' copy]({T.TGE_PAGE}) on Source
Cooperative (`{T.TGE_CHM}`), which its [README]({T.TGE_README}) calls a "{T.TGE_QUOTE}".
The copy keeps Meta's file names (the quadkey) and the CC BY 4.0 licence. Each sync lists
both buckets. While a tile is missing from TGE's copy, differs in size, or differs in MD5
where both ETags are plain MD5s, it holds this collection back rather than link it. Meta's original copy is linked from the collection
(`rel: via`). The observation-date GeoJSON, CHMv1 and HRSL stay in Meta's bucket.

## Observation dates

The publisher's per-tile GeoJSON (`metadata/<quadkey>.geojson`) holds polygons, each with
one `acq_date`; the [AWS registry entry]({T.REG_V2}) calls them "Geojson files with
observation date". The {n(s['date_files'])} files total {tb(s['date_bytes'])}. `tools/convert_dates.py` read each one once and:

- put the distinct dates, sorted, in each index row (`acquisition_dates`), with each date's
  share of the tile's polygon area (`acquisition_date_shares`), and set `start_datetime` and
  `end_datetime` to the first and last date;
- wrote every polygon to `dates/qk=<NN>/acquisition-dates.parquet` ({n(nd)} rows), with
  the geometry simplified at 3e-5 degrees (about 3 m at the equator, under three 1.2 m
  pixels), topology preserved and made valid. The original GeoJSON stays linked on each
  row as the full-precision source, with its sha256.

## Quickstart

The CHMv2 tiles over São Paulo, with their image dates:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, acquisition_dates, assets.chm.href AS cog
FROM read_parquet('{T.S3}/canopy-height/chm-v2/index/qk=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < -46.63 AND bbox.xmax > -46.63 AND bbox.ymin < -23.55 AND bbox.ymax > -23.55;
```

The image date under one point in São Paulo:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SELECT tile, acq_date
FROM read_parquet('{T.PUBLIC}/canopy-height/chm-v2/dates/qk=21/acquisition-dates.parquet')
WHERE bbox.xmin < -46.63 AND bbox.xmax > -46.63 AND bbox.ymin < -23.55 AND bbox.ymax > -23.55
  AND ST_Contains(geometry, ST_Point(-46.63, -23.55));
```

Open a COG with GDAL, rasterio or a browser COG reader from its `href`: TGE's copy allows
anonymous range reads and sends CORS headers.

## Files

{checksum_note(c)}

{files_line(c)}

## Suitable uses

- Tree canopy height at the scale of single trees, for the carbon and habitat studies the
  CHMv2 paper names.
- Finding the image date behind each pixel before comparing with other data.

## Not suitable for

- Change detection between dates: each tile is one model run over images of mixed dates.
- Statistics that treat 0 as no data: the [10 m README]({T.V2_10M_README}) says "{T.V2_10M_WATER}"
"""


def sec_chm_v2_10m(cid: str, c: dict) -> str:
    s = c["stats"]
    return f"""## What the data shows

The publisher's [README]({T.V2_10M_README}) says the tiles were made "{T.V2_10M_DERIVED}".
It warns: "{T.V2_10M_MEAN}" and
"{T.V2_10M_WATER}" It also says "{T.V2_10M_POLAR}", so mask high latitudes for global
statistics.

`start_datetime` and `end_datetime` span the observation dates of the 1 m tiles inside each
tile; {n(s['undated'])} tiles have no dated 1 m tile inside and carry the full span.

## Quickstart

The 10 m tiles over the Congo Basin, largest p95 file first:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, assets.mean.href AS mean_cog, assets.p95."file:size" AS p95_bytes
FROM read_parquet('{T.S3}/canopy-height/chm-v2-10m/index/qk=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 24 AND bbox.xmax > 14 AND bbox.ymin < 2 AND bbox.ymax > -4
ORDER BY p95_bytes DESC LIMIT 5;
```

## Files

{checksum_note(c)}

{files_line(c)}
"""


def sec_chm_v1(cid: str, c: dict) -> str:
    s = c["stats"]
    return f"""## What the data shows

The [CHMv1 paper]({T.V1_ARXIV}) says: "{T.V1_ABSTRACT}" It reports that the authors
"{T.V1_MAE}" against held-out lidar. The publisher's [readme.txt]({T.V1_README}) gives the
unit as "{T.V1_UNITS}".

Every tile in `tiles.geojson` has a GeoTIFF ({n(s['items'])}). {n(s['masks'])} have a
cloud-cover mask (`mask`), of which the readme says "{T.V1_MASK}", and
{n(s['date_files'])} an observation-date GeoJSON.

**The tiles are not cloud-optimized.** Each is a 65,536 by 65,536 pixel GeoTIFF in strips one
row high, with no internal overviews, although the readme calls them COGs. A window read
still works with GDAL, but costs one request per row and has no low-resolution levels.
Converting {tb(s['data_bytes'])} was beyond this mirror's budget.

## Dates

{v1_dates_note(s)} The raster has no documentation. Its values are multiples of 1/12; for
tile 023013213 they matched the months of the polygons in the tile's observation-date
GeoJSON as (year - 2000) + month / 12 (2019-07 is 19.583, 2020-01 is 20.083). The raster
covers 2002-03 to 2020-08.

## Quickstart

The CHMv1 tile under a point in Kinshasa, with its cloud mask:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, start_datetime, end_datetime, assets.chm.href AS tif, assets.mask.href AS mask
FROM read_parquet('{T.S3}/canopy-height/chm-v1/index/qk=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 15.3 AND bbox.xmax > 15.3 AND bbox.ymin < -4.3 AND bbox.ymax > -4.3;
```

## Files

{checksum_note(c)}

{files_line(c)}

## Not suitable for

- Browser or tile-server display straight from the bucket: the GeoTIFFs are stripped and
  the bucket sends no CORS headers. Use CHMv2, which is cloud-optimized.
"""


def sec_chm_v1d(cid: str, c: dict) -> str:
    return f"""## What the data shows

The publisher's [readme.txt]({T.V1_README}) describes these "Downsampled datasets": uint16,
no-data 65535, at 1/4000 degree, file names giving the top-left corner. It warns that "The
downsampling procedure introduces systematic effects in the data due to the smearing-out of
small length-scale peaks and troughs in the high resolution canopy height map."

Seven tiles are named and georeferenced at 180 to 190 E, the same ground as 180 to 170 W.
Their footprints are written at 180 to 170 W. The GeoTIFFs are stripped, not cloud-optimized.

## Quickstart

The 95th-percentile height, canopy cover and cloud mask files of the tile over the central Amazon:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, assets.p95.href AS p95, assets.cover.href AS cover, assets.clouds.href AS clouds
FROM read_parquet('{T.S3}/canopy-height/chm-v1-downsampled/index/lat_top=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin <= -60 AND bbox.xmax > -60 AND bbox.ymin < -3 AND bbox.ymax >= -3;
```

## Files

{checksum_note(c)}

{files_line(c)}
"""


COUNTED = {"total population": "people (total population)"}
HRSL_CITIES = {
    "hrsl-general": ("Delhi", 77.21, 28.61),
    "hrsl-men": ("Lagos", 3.4, 6.45),
    "hrsl-women": ("Nairobi", 36.82, -1.29),
    "hrsl-children-under-five": ("Dhaka", 90.41, 23.81),
    "hrsl-youth-15-24": ("Mexico City", -99.13, 19.43),
    "hrsl-elderly-60-plus": ("Rome", 12.5, 41.9),
    "hrsl-women-of-reproductive-age-15-49": ("Addis Ababa", 38.74, 9.03),
}


def hrsl_layer(cid: str) -> tuple[str, str, str]:
    """(layer, csv type, what it counts) of an HRSL collection."""
    return next((k, v[1], v[2]) for k, v in HRSL.items() if v[0] == cid)


NCL_BOX = "longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4"


def ncl_csv(t: str) -> str:
    """The two March 2023 CSV tiles of one layer that cover New Caledonia."""
    return (f"read_csv(['{T.UP}/demographic_csvs/{t}/{t}_lat_-30_lon_160.csv',\n"
            f"                '{T.UP}/demographic_csvs/{t}/{t}_lat_-20_lon_160.csv'])")


def ncl_sum(t: str) -> str:
    col = "population" if t == "population" else t
    return f"(SELECT sum({col}) FROM {ncl_csv(t)}\n   WHERE {NCL_BOX})"


# Measured over New Caledonia's box (the hrsl-general check): (people, prose, SQL, expected).
HRSL_NCL = {
    "hrsl-men": (
        "144,734.3",
        "Men and women add up to the total population: over New Caledonia's box,"
        " 144,734.3 men and 140,756.7 women make the 285,491.0 people of "
        "`hrsl-general`.",
        lambda: (f"SELECT round({ncl_sum('men')}, 1) AS men,\n"
                 f"       round({ncl_sum('women')}, 1) AS women,\n"
                 f"       round({ncl_sum('population')}, 1) AS total"),
        "men <> 144734.3 OR women <> 140756.7 OR round(men + women, 1) <> total"),
    "hrsl-women": (
        "140,756.7",
        "A box around Nouméa (166.3 to 166.6 E, 22.35 to 22.15 S) holds 83,434.8 of the "
        "140,756.7 women over New Caledonia's box, 59.3%.",
        lambda: ("SELECT round(sum(women) FILTER (WHERE longitude BETWEEN 166.3 AND 166.6\n"
                 "         AND latitude BETWEEN -22.35 AND -22.15), 1) AS noumea_box,\n"
                 "       round(sum(women), 1) AS all_women\n"
                 f"FROM {ncl_csv('women')}\nWHERE {NCL_BOX}"),
        "noumea_box <> 83434.8"),
    "hrsl-children-under-five": (
        "23,028.2",
        "The child-woman ratio, children under five per woman aged 15 to 49, is 0.303 over "
        "New Caledonia's box (23,028.2 children, 75,965.3 women).",
        lambda: (f"SELECT round({ncl_sum('children_under_five')}\n"
                 f"       / {ncl_sum('women_of_reproductive_age_15_49')}, 3) AS child_woman_ratio"),
        "child_woman_ratio <> 0.303"),
    "hrsl-youth-15-24": (
        "46,561.9",
        "Cell values are fractions of a person: over New Caledonia's box, none of the 102,532 "
        "cells holds a whole young person aged 15 to 24, and the largest value is 0.98.",
        lambda: (f"SELECT count(*) AS cells, round(max(youth_15_24), 2) AS max_per_cell\n"
                 f"FROM {ncl_csv('youth_15_24')}\nWHERE {NCL_BOX}"),
        "cells <> 102532 OR max_per_cell <> 0.98"),
    "hrsl-elderly-60-plus": (
        "31,438.4",
        "People aged 60 and over per child under five (not the standard ageing index, which "
        "counts all under-15s) is 1.365 over New "
        "Caledonia's box (31,438.4 elderly, 23,028.2 children).",
        lambda: (f"SELECT round({ncl_sum('elderly_60_plus')}\n"
                 f"       / {ncl_sum('children_under_five')}, 3) AS elderly_per_child"),
        "elderly_per_child <> 1.365"),
    "hrsl-women-of-reproductive-age-15-49": (
        "75,965.3",
        "Women aged 15 to 49 are 54.0% of all women over New Caledonia's box (75,965.3 of "
        "140,756.7).",
        lambda: (f"SELECT round(100 * {ncl_sum('women_of_reproductive_age_15_49')}\n"
                 f"       / {ncl_sum('women')}, 1) AS pct_of_women"),
        "pct_of_women <> 54.0"),
}


def hrsl_ncl_section(cid: str) -> str:
    people, prose, sql, bad = HRSL_NCL[cid]
    q = sql()
    t, what = hrsl_layer(cid)[1:]
    total = people.replace(",", "")
    return f"""
## New Caledonia, from the CSVs

{prose} This layer's CSV rows there sum to {people} {what}. The box is the one
`hrsl-general` checks against its COGs.

```sql
INSTALL httpfs; LOAD httpfs;
{q};
```

<!-- The stated figures: a row here disproves them (a NULL counts as a row).
SELECT * FROM ({q}) WHERE ({bad}) IS NOT FALSE
-->

<!-- This layer's stated total: a row here disproves it.
SELECT * FROM (SELECT round(sum({t}), 1) AS total FROM {ncl_csv(t)}
  WHERE {NCL_BOX}) WHERE total IS DISTINCT FROM {total}
-->
"""


def sec_hrsl(cid: str, c: dict) -> str:
    s = c["stats"]
    layer, csvtype, what = hrsl_layer(cid)
    city, x, y = HRSL_CITIES[cid]
    general = cid == "hrsl-general"
    split = ("The six other layers split this total by sex and age." if general else
             "[hrsl-general](../hrsl-general/README.md) is the total population; it also has "
             "the zonal-sum check against the CSVs.")
    check = f"""
## Check: a zonal sum against the CSV

The COGs and the March 2023 CSVs agree. Over New Caledonia's bounding box (163.5 to 168.3 E,
22.8 to 19.4 S), the sum of the latest VRT's pixels, read with rasterio, is 285,491.0 people
in 102,532 cells (the comment gives the output):

```python
import rasterio, numpy as np
from rasterio.windows import from_bounds
url = "{T.UP}/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt"
with rasterio.open("/vsicurl/" + url) as r:
    a = r.read(1, window=from_bounds(163.5, -22.8, 168.3, -19.4, transform=r.transform))
print(round(float(np.nansum(a)), 1), int(np.count_nonzero(~np.isnan(a))))  # 285491.0 102532
```

The CSV rows of the same box give the same total:

```sql
SELECT count(*) AS cells, round(sum(population), 1) AS people
FROM read_csv(['{T.UP}/demographic_csvs/population/population_lat_-30_lon_160.csv',
               '{T.UP}/demographic_csvs/population/population_lat_-20_lon_160.csv'])
WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4;
```

It returns 102,532 cells and 285,491.0 people. The older per-country CSVs
(`csv/month=2019-06/`) are an earlier release and do not match the current COGs: for New
Caledonia they hold 104,920 cells and 263,118 people.

```sql
SELECT count(*) AS cells, round(sum(population)) AS people
FROM read_csv('{T.UP}/csv/month=2019-06/country=NCL/type=total_population/NCL_total_population.csv.gz');
```

<!-- The stated totals: a row here disproves them.
SELECT * FROM (
  SELECT count(*) AS cells, round(sum(population), 1) AS people
  FROM read_csv(['{T.UP}/demographic_csvs/population/population_lat_-30_lon_160.csv',
                 '{T.UP}/demographic_csvs/population/population_lat_-20_lon_160.csv'])
  WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
WHERE cells <> 102532 OR people IS DISTINCT FROM 285491.0
UNION ALL
SELECT * FROM (
  SELECT count(*) AS cells, round(sum(population)) AS people
  FROM read_csv('{T.UP}/csv/month=2019-06/country=NCL/type=total_population/NCL_total_population.csv.gz'))
WHERE cells <> 104920 OR people IS DISTINCT FROM 263118
-->
""" if general else hrsl_ncl_section(cid)
    return f"""## This layer

Each pixel is the estimated number of {COUNTED.get(what, what)} in its 1 arc-second cell. {split} The CSV
twin of each tile is under `demographic_csvs/{csvtype}/` in the bucket,
and [`{layer}-latest.vrt`]({T.UP}/{s['vrt']['key']}) mosaics the {n(s['items'])} tiles
indexed here.
{check}
## Quickstart

The tile that holds {city}, with its release and CSV:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog, assets.csv.href AS csv
FROM read_parquet('{T.S3}/population-density/{cid}/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < {x} AND bbox.xmax > {x} AND bbox.ymin < {y} AND bbox.ymax > {y};
```
"""


def hrsl_group_text(cs: dict) -> str:
    """What every HRSL layer shares: the releases, the partitions, the uses."""
    c = cs["hrsl-general"]
    s = c["stats"]
    vers = ", ".join(f"{v} ({k})" for v, k in sorted(
        s["versions"].items(), key=lambda kv: [int(x) for x in kv[0].split(".")]))
    same = all(cs[k]["stats"]["versions"] == s["versions"]
               and {p: q["rows"] for p, q in cs[k]["stats"]["partitions"].items()}
               == {p: q["rows"] for p, q in s["partitions"].items()}
               for k in GROUPS["population-density"]["children"])
    rows = ["| Partition | Tiles |", "|---|---:|"] + [
        f"| `lat_south={v}` | {n(p['rows'])} |" for v, p in sorted(
            s["partitions"].items(), key=lambda kv: int(kv[0]))]
    layout = ("All seven layers have the same tiles, releases and partitions:" if same else
              "Releases and partitions of `hrsl-general` (the other layers differ; see their "
              "collection JSON):")
    return f"""## What the data shows

The [AWS registry entry]({T.REG_HRSL}) describes HRSL: "{T.HRSL_DESC}" Cells with no
building are NaN, not 0. See Meta's [methodology page]({T.HRSL_METHOD}).

The publisher adds each new release of a tile beside the older ones (`v1/`, `v1.5/`) and
lists releases in its [release feed]({T.HRSL_RSS}); `-latest.vrt` mosaics one file per
area, and each layer indexes that VRT's tiles. Every COG is hashed (sha256 in
`file:checksum`). {layout} {n(s['items'])} tiles, by release {vers}.

{chr(10).join(rows)}

Each partition's index is `<layer>/index/lat_south=<N>/items.parquet`.

## Suitable uses

- Micro-planning for vaccination and disaster response, at settlement scale.
- Weighting other data by where people live.

## Not suitable for

- Change over time: each area is one release, and releases differ in date by area.
- Areas with no buildings visible in the imagery, which hold no people in these layers.
"""


def grid_group_text() -> str:
    return f"""## What the data shows

The [HDX record]({T.HDX}) says: "{T.GRID_NOTES}" Its methodology: "{T.GRID_METHOD}" And:
"{T.GRID_ACCURACY}". The record adds: "{T.GRID_CAVEAT}" See [Gridfinder]({T.GRIDFINDER}).

## Suitable uses

- A first estimate of where medium-voltage lines run, for electrification and energy access
  planning, where no utility data is open.

## Not suitable for

- Engineering or asset records: the lines are inferred from night lights and roads, with
  about 70% accuracy by the publisher's estimate, and date from 2019.
"""


def sec_grid(cid: str, c: dict) -> str:
    g = load("grid")
    if cid == "grid-cells":
        per = g["cells"]["per_country"]
        names = {v["iso"]: v["name"] for v in g["rasters"]["countries"].values()}
        table = "\n".join(f"| {names[i]} | {i} | {n(per[i])} |" for i in sorted(per))
        return f"""## The cells

| Country | ISO | Cells |
|---|---|---:|
{table}

Each CSV row is a point at the exact centre of a zoom-15 Bing Maps tile (the build checks
every one), and `grid` is 1 in every row. The HDX record says "{T.GRID_RES}", but the CSV
file names say `_15` and the points sit on zoom-15 centres. `grid-cells.parquet` holds every
country; each country item links its own file.

## Quickstart

Cells per country:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT country, count(*) AS cells
FROM read_parquet('{T.PUBLIC}/electrical-grid/grid-cells/grid-cells.parquet')
GROUP BY country ORDER BY cells DESC;
```
"""
    countries = g["rasters"]["countries"]
    rasters = "\n".join(f"| {v['name']} | {v['shape'][1]} × {v['shape'][0]} | {n(v['cells'])} |"
                        for _s, _c, v in GRID_ORDER(countries))
    mw = countries["malawi"]
    return f"""## The rasters

| Country | Columns × rows | Cells of 1 |
|---|---|---:|
{rasters}

The GeoTIFFs on HDX have no CRS. Their grid matches the CSV coordinates in degrees, so the
COGs declare EPSG:4326; the values (1 on a modelled line, nodata -9999, Float32) are
unchanged. They are a raster form of the same model output as `grid-cells`.

## Quickstart

Count Malawi's grid cells with rasterio (the comment gives the output):

```python
import rasterio, numpy as np
url = "{T.PUBLIC}/electrical-grid/grid-rasters/malawi/malawi.tif"
with rasterio.open(url) as r:
    print(r.crs, r.width, r.height, int(np.count_nonzero(r.read(1) == 1)))  # EPSG:4326 {mw['shape'][1]} {mw['shape'][0]} {mw['cells']}
```
"""


AG_FACTS = {
    "chm-v2": [
        "Rasters: Byte COGs of canopy height in metres, EPSG:3857, `gsd` 1.19 m, linked in "
        "Taylor Geospatial Engine Labs' copy on Source Cooperative "
        "(`https://data.source.coop/tge-labs/meta-chm-v2/chm/<quadkey>.tif`), which sends "
        "CORS headers. Meta's original bucket does not.",
        "Observation dates: `acquisition_dates` per row; the polygons are in "
        "`dates/qk=<NN>/acquisition-dates.parquet`, whose `tile` is the index `id` and `NN` "
        "its first two digits.",
        "Related: `chm-v2-10m`, whose `id` is the first seven digits of a CHMv2 quadkey.",
    ],
    "chm-v2-10m": [
        "Rasters: two COGs per row, `assets.mean` and `assets.p95`, EPSG:3857, `gsd` 9.55 m.",
        "`id` is a zoom-7 quadkey; the CHMv2 tiles inside it have quadkeys that start with it.",
        "Related: `chm-v2`, the 1 m tiles these were derived from.",
    ],
    "chm-v1": [
        "Rasters: Byte GeoTIFFs of canopy height in metres, EPSG:3857, `gsd` 1.19 m, stripped "
        "(not cloud-optimized): a window read costs one request per row.",
        "`assets.mask` is the cloud mask, false where the source image was cloudy.",
        "Tile dates come from the acquisition-date raster, hosted as the collection asset "
        "`acquisition-date`.",
        "Related: `chm-v1-downsampled` summarises these tiles; `chm-v2` supersedes them.",
    ],
    "chm-v1-downsampled": [
        "Rasters: one stripped uint16 GeoTIFF per statistic, nodata 65535, EPSG:4326, "
        "1/4000 degree.",
        "The partition key `lat_top` is the top-edge latitude (path only); the `lat_tile` "
        "column holds the same value.",
        "Related: `chm-v1`, the 1 m tiles these statistics summarise.",
    ],
}


def coll_agents(cid: str, c: dict) -> str:
    path = f"{c['group']}/{cid}"
    if c["group"] == "electrical-grid":
        if cid == "grid-cells":
            q = f"""- CRS: OGC:CRS84. Join key: `quadkey` (zoom 15); `country` is ISO 3166-1 alpha-3.

```sql
INSTALL httpfs; LOAD httpfs;
SELECT country, quadkey FROM read_parquet('{T.PUBLIC}/{path}/grid-cells.parquet')
WHERE bbox.xmin < 7.5 AND bbox.xmax > 7.4 AND bbox.ymin < 9.1 AND bbox.ymax > 9.0;
```

<!-- Every CSV row has grid = 1; any other value disproves the claim.
SELECT grid FROM read_parquet('{T.PUBLIC}/{path}/grid-cells.parquet') WHERE grid <> 1
-->"""
        else:
            q = f"""- CRS: EPSG:4326, assigned by this mirror (the source GeoTIFFs declare none).
- Values: 1 on a modelled line, nodata -9999, Float32. `country` is ISO 3166-1 alpha-3.

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, assets.data.href FROM read_parquet('{T.PUBLIC}/{path}/items.parquet') ORDER BY id;
```"""
        return f"""# Agent guide: {c['title']}

{q}

Shared notes for the grid: [../AGENTS.md](../AGENTS.md).
"""
    key = c["key"]
    s3glob = f"{T.S3}/{path}/index/{key}=*/items.parquet"
    required = REQUIRED_ASSETS.get(cid, ["data"])
    missing = " OR ".join(f"assets.{a}.href IS NULL" for a in required)
    check = f"""<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('{s3glob}') WHERE {missing}
-->"""
    if c["group"] == "population-density" and cid != "hrsl-general":
        check = ""  # each layer's README has its own claim check
    if c["group"] == "population-density":
        layer, csvtype, what = hrsl_layer(cid)
        city, x, y = HRSL_CITIES[cid]
        facts = [f"Counts {what} per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where "
                 "there is no building.",
                 f"`assets.csv` is the same tile as CSV, from `demographic_csvs/{csvtype}/`.",
                 "Over New Caledonia's box the CSVs hold "
                 + ("285,491.0 people, as the COGs do" if cid == "hrsl-general" else
                    f"{HRSL_NCL[cid][0]} {what}") + " (see README.md).",
                 "Related: " + ("the six other layers split this total by sex and age."
                                if cid == "hrsl-general" else
                                "`hrsl-general` holds the total population.")]
        q = f"""The tile over {city}:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('{s3glob}', hive_partitioning = true)
WHERE bbox.xmin < {x} AND bbox.xmax > {x} AND bbox.ymin < {y} AND bbox.ymax > {y};
```"""
        if cid in HRSL_NCL:
            q += f"""

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
{HRSL_NCL[cid][2]()};
```"""
    else:
        facts = AG_FACTS[cid]
        q = f"""Rows per partition (`{key}`):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT {key}, count(*) AS tiles
FROM read_parquet('{s3glob}', hive_partitioning = true)
GROUP BY {key} ORDER BY {key};
```"""
    extra = ""
    if cid == "chm-v2":
        extra = f"""
Observation-date polygons, one partition per quadkey prefix:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT acq_date, count(*) AS polygons
FROM read_parquet('{T.S3}/{path}/dates/qk=*/acquisition-dates.parquet')
GROUP BY acq_date ORDER BY polygons DESC LIMIT 5;
```
"""
    bullets = "\n".join(f"- {f}" for f in facts)
    return f"""# Agent guide: {c['title']}

{bullets}

{q}

{check}
{extra}
Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
"""


GROUP_KEYS = {"canopy-height": "`qk`, the first two quadkey digits, or `lat_top` for "
                              "chm-v1-downsampled",
              "population-density": "`lat_south`, the tile's south edge"}
GROUP_TIME = {
    "canopy-height": ("`datetime` is null; use `start_datetime` and `end_datetime`, the span "
                      "of the source image dates. Where `dated` is false the tile has no "
                      "observation date and carries the collection's whole span."),
    "population-density": ("`datetime` is when Meta released the tile's file (its S3 "
                           "LastModified time). It is not the population reference year, "
                           "which the files do not give. There is no `start_datetime` or "
                           "`end_datetime`."),
}


def group_docs(gid: str, g: dict, children: dict) -> tuple[str, str]:
    rows = "\n".join(f"| [{children[c]['title']}]({browser(f'{gid}/{c}/collection.json')}) | "
                     f"{children[c]['summary']} | [README]({c}/README.md) · "
                     f"[agent guide]({c}/AGENTS.md) |" for c in g["children"])
    layout = ""
    if gid in GROUP_TIME:
        layout = f"""
## Index layout

Each collection indexes the publisher's tiles as STAC-GeoParquet, Hive-partitioned on a key
that is in the path only ({GROUP_KEYS[gid]}). Each row is one tile; its files are in `assets.<key>.href`. {GROUP_HOSTS[gid]} {GROUP_TIME[gid]}

{browser_note(gid)}

## Index columns

The columns every collection here shares (each collection README lists its own):

{col_rows(SHARED[gid])}
"""
    extra = {"population-density": hrsl_group_text(children),
             "electrical-grid": grid_group_text() + f"\n{browser_note(gid)}\n"}.get(gid, "")
    readme = f"""# {g['title']}

{nav_line(f'{gid}/catalog.json')}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

{readme_text(g['desc'])}

| Collection | Holds | Docs |
|---|---|---|
{rows}
{layout}
{extra}
## License and citation

CC BY 4.0, [legal code]({T.LICENSE_URL}).
{CITES[gid]}
"""
    choose = {
        "canopy-height": ("Use `chm-v2` for current 1 m canopy height (cloud-optimized, with "
                          "per-tile dates), `chm-v2-10m` for regional or global work, "
                          "`chm-v1` only to compare with the 2024 release, and "
                          "`chm-v1-downsampled` for CHMv1 canopy cover statistics."),
        "population-density": ("Use `hrsl-general` for total population; the other six "
                               "collections split it by sex and age. Every layer has the same "
                               "tile grid and file names, so a query written for one runs on "
                               "the others with the collection id changed."),
        "electrical-grid": ("Use `grid-cells` for analysis (GeoParquet with quadkeys) and "
                            "`grid-rasters` for the country rasters. The data is a 2019 model "
                            "output, not a utility record."),
    }[gid]
    shared = ""
    if gid in GROUP_TIME:
        shared = f"""
- Each index is STAC-GeoParquet, Hive-partitioned on the key the collection guide names (in
  the path only). Read all partitions with the s3:// glob; over HTTPS, name one partition
  at a time.
- Each row is one publisher tile. Its files are in `assets.<key>.href`. {GROUP_HOSTS[gid]}
- Filter on `bbox` first: it skips row groups.
- {GROUP_TIME[gid]}
- Column list: `table:columns` in each collection.json, or the tables in the READMEs.
"""
    agents = f"""# Agent guide: {g['title']}

{choose}
{shared}
Each collection's AGENTS.md has its own facts and queries.
"""
    return readme, agents


GROUP_HOSTS = {
    "canopy-height": ("The CHMv2 COGs are in Taylor Geospatial Engine Labs' copy on Source "
                      "Cooperative (anonymous range reads, CORS). Every other file stays in "
                      "Meta's bucket (`dataforgood-fb-data`, us-east-1, anonymous range "
                      "reads, no CORS)."),
    "population-density": ("They stay in Meta's bucket (`dataforgood-fb-data`, us-east-1, "
                           "anonymous range reads, no CORS)."),
}


SECTIONS = {"chm-v2": sec_chm_v2, "chm-v2-10m": sec_chm_v2_10m, "chm-v1": sec_chm_v1,
            "chm-v1-downsampled": sec_chm_v1d, "population-density": sec_hrsl,
            "electrical-grid": sec_grid}


REQUIRED_ASSETS = {"chm-v2": ["chm"], "chm-v2-10m": ["mean", "p95"], "chm-v1": ["chm"],
                   "chm-v1-downsampled": list(("avg", "median", "p95", "stdev", "cover",
                                               "cover5m", "count", "count5m", "clouds"))}


def root_docs(counts: dict) -> tuple[str, str]:
    readme = f"""# Meta Data for Good: canopy height, population and electrical grid

{nav_line('catalog.json')}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

{readme_text(DESC_ROOT)}

| Catalog | Holds | Docs |
|---|---|---|
| [{GROUPS['canopy-height']['title']}]({browser('canopy-height/catalog.json')}) | CHMv2 ({n(counts['chm-v2'])} tiles), its 10 m derivative, CHMv1 ({n(counts['chm-v1'])} tiles) and CHMv1 statistics | [README](canopy-height/README.md) |
| [{GROUPS['population-density']['title']}]({browser('population-density/catalog.json')}) | Seven HRSL layers, {n(counts['hrsl-general'])} tiles each | [README](population-density/README.md) |
| [{GROUPS['electrical-grid']['title']}]({browser('electrical-grid/catalog.json')}) | Grid cells as GeoParquet and PMTiles, and six COGs | [README](electrical-grid/README.md) |

## What this catalog hosts

The canopy height and HRSL files stay in Meta's public bucket on the Registry of Open Data
on AWS (`s3://dataforgood-fb-data`, us-east-1), except the CHMv2 COGs, which are linked in
[Taylor Geospatial Engine Labs' copy]({T.TGE_PAGE}) on Source Cooperative because Meta's
bucket sends no CORS headers. This catalog links the files in place and hosts
STAC-GeoParquet indexes of every tile, overview COGs, footprint tiles, styles and
documentation, plus two conversions: the CHMv2 observation-date polygons and CHMv1's
acquisition-date raster. The electrical grid data comes from HDX and is converted in full.

## How this catalog stays current

A [weekly job]({T.REPO}/blob/main/.github/workflows/sync.yml) lists the publisher's prefixes,
TGE's copy of the CHMv2 tiles and the HDX record, and compares them with the state of the
last build. While TGE's copy lags Meta's bucket, it holds the CHMv2 collections back and
reports the lag as an issue. It rebuilds only the
collections whose files changed, and reports a new product or version as an issue rather
than adding it. See the [source repository]({T.REPO}#how-this-mirror-stays-current).

## License

CC BY 4.0, [legal code]({T.LICENSE_URL}), for all three datasets, as the AWS registry entries
and the HDX record state.

## Maintainer

[Portolan Mirrors]({T.ABOUT}), {T.CONTACT}. Report problems in the
[issue tracker]({T.REPO}/issues).
"""
    agents = f"""# Agent guide: Meta Data for Good

Every claim here is quoted from a source or measured from the data.

- Three subcatalogs: `canopy-height`, `population-density`, `electrical-grid`. Each has an
  AGENTS.md that says which collection to use.
- Tiled collections are STAC-GeoParquet indexes, Hive-partitioned. Read them with DuckDB:
  `SET s3_region = 'us-west-2'` and the `s3://us-west-2.opendata.source.coop/...` glob each
  collection guide gives. Over HTTPS, read one partition at a time.
- CHMv2 COGs are in TGE's copy on Source Cooperative
  (`https://data.source.coop/tge-labs/meta-chm-v2/chm/`): anonymous range reads and CORS.
- The other linked rasters are in `s3://dataforgood-fb-data` (us-east-1): anonymous reads and
  range requests work; browsers are blocked (no CORS).

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS chmv2_tiles
FROM read_parquet('{T.S3}/canopy-height/chm-v2/index/qk=*/items.parquet');
```
"""
    return readme, agents


DESC_ROOT = ("A Portolan catalog of three open datasets from Data for Good at Meta: the global "
             "canopy height maps made with the World Resources Institute (versions 1 and 2), "
             "the High Resolution Settlement Layer population maps made with CIESIN, and the "
             "modelled electrical distribution grid of six African countries. All are CC BY "
             "4.0. Read [AGENTS.md](AGENTS.md) before you query.")


# =========================================================== main

UPSTREAM: dict = {}
SYNCED: dict = {}


def main() -> None:
    global UPSTREAM
    UPSTREAM = load("upstream_files")
    SYNCED.update(load("synced"))
    cs = colls()
    cs.update(make_grid())
    for cid, c in cs.items():
        c["id"] = cid
    for gid in GROUPS:
        SHARED[gid] = shared_cols(gid, cs)
    done: dict[str, dict] = {}
    for cid, c in cs.items():
        if c["group"] == "electrical-grid":
            links = make_grid_items(cid, c)
            done[cid] = finish_collection(cid, c, f"{c['group']}/{cid}", links, None)
        else:
            done[cid] = make_tiled(cid, c)
        path = CATALOG / c["group"] / cid
        (path / "README.md").write_text(coll_readme(cid, c, done[cid]))
        (path / "AGENTS.md").write_text(coll_agents(cid, c))
    for gid, g in GROUPS.items():
        gdir = CATALOG / gid
        cat = {"type": "Catalog", "stac_version": "1.1.0",
               "stac_extensions": [EXT["portolan"]], "id": gid, "title": g["title"],
               "description": g["desc"], "updated": SYNCED[gid],
               "links": [{"rel": "root", "href": "../catalog.json", "type": JSONT},
                         {"rel": "parent", "href": "../catalog.json", "type": JSONT},
                         {"rel": "self", "href": f"{T.PUBLIC}/{gid}/catalog.json", "type": JSONT},
                         *doc_links("Catalog"), LICENSE_LINK,
                         *nav_links(f"{gid}/catalog.json", g["title"]),
                         *[{"rel": "child", "href": f"./{c}/collection.json", "type": JSONT,
                            "title": cs[c]["title"]} for c in g["children"]]]}
        write_json(gdir / "catalog.json", cat)
        r, a = group_docs(gid, g, cs)
        (gdir / "README.md").write_text(r)
        (gdir / "AGENTS.md").write_text(a)
    root = {"type": "Catalog", "stac_version": "1.1.0",
            "stac_extensions": [EXT["portolan"], EXT["contacts"]], "id": SLUG,
            "title": "Meta Data for Good: canopy height, population and electrical grid",
            "description": DESC_ROOT,
            "keywords": ["canopy height", "population", "electricity", "Meta", "Data for Good",
                         "COG", "GeoParquet"],
            "contacts": CONTACTS, "updated": max(SYNCED.values()),
            "links": [{"rel": "root", "href": "./catalog.json", "type": JSONT,
                       "title": "Meta Data for Good"},
                      {"rel": "self", "href": f"{T.PUBLIC}/catalog.json", "type": JSONT,
                       "title": "Meta Data for Good"},
                      *doc_links("Catalog"),
                      {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
                       "title": "Catalog icon"},
                      LICENSE_LINK,
                      *nav_links("catalog.json", "Meta Data for Good"),
                      *[{"rel": "child", "href": f"./{g}/catalog.json", "type": JSONT,
                         "title": GROUPS[g]["title"]} for g in GROUPS]]}
    write_json(CATALOG / "catalog.json", root)
    r, a = root_docs({k: v["stats"].get("items", 0) for k, v in cs.items()})
    (CATALOG / "README.md").write_text(r)
    (CATALOG / "AGENTS.md").write_text(a)
    print(f"wrote catalog/: {len(cs)} collections")


if __name__ == "__main__":
    main()
