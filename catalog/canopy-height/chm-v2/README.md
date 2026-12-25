# Canopy height v2 (CHMv2), global, 1 m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

An index of the 213,109 tiles of Meta and WRI's [global canopy height map, version 2](https://registry.opendata.aws/dataforgood-fb-forestsv2/) (CHMv2), released in 2026. Each tile is a Web Mercator quadkey tile at zoom 10, a Byte cloud-optimized GeoTIFF of canopy height in metres at about 1.19 m per pixel. The rows link the COGs in Taylor Geospatial Engine Labs' copy on Source Cooperative, which browsers can read (same file names and sizes as Meta's), and the publisher's per-tile observation-date GeoJSON in Meta's AWS bucket, and give each tile's satellite image dates. This catalog also converts the observation-date polygons to GeoParquet. The index is split into Hive partitions by the first two digits of the quadkey.

## What the data shows

The [CHMv2 paper](https://arxiv.org/abs/2603.06382) says: "Here we present CHMv2, a global, meter-resolution canopy height map derived from high-resolution optical satellite imagery using a depth-estimation model built on DINOv3 and trained against ALS canopy height models." Each pixel is a predicted canopy
height in metres (Byte). The [AWS registry entry](https://registry.opendata.aws/dataforgood-fb-forestsv2/) credits the source imagery
to Vantor.

Every tile has a footprint in the publisher's `tiles.geojson` and a COG in Meta's bucket
(213,109 of each). 208,602 tiles also have an observation-date GeoJSON;
the other 4,507 carry the full date span of the collection,
2002-03-08 to 2020-08-31, and an empty `acquisition_dates` list.

## Where the COGs are

Meta's bucket (`s3://dataforgood-fb-data`) sends no CORS headers, so browsers cannot read
it. The `chm` hrefs point at [Taylor Geospatial Engine Labs' copy](https://source.coop/tge-labs/meta-chm-v2) on Source
Cooperative (`https://data.source.coop/tge-labs/meta-chm-v2/chm/`), which its [README](https://data.source.coop/tge-labs/meta-chm-v2/README.md) calls a "CORS mirror of Meta's".
The copy keeps Meta's file names (the quadkey) and the CC BY 4.0 licence. Each sync lists
both buckets. While a tile is missing from TGE's copy, differs in size, or differs in MD5
where both ETags are plain MD5s, it holds this collection back rather than link it. Meta's original copy is linked from the collection
(`rel: via`). The observation-date GeoJSON, CHMv1 and HRSL stay in Meta's bucket.

## Observation dates

The publisher's per-tile GeoJSON (`metadata/<quadkey>.geojson`) holds polygons, each with
one `acq_date`; the [AWS registry entry](https://registry.opendata.aws/dataforgood-fb-forestsv2/) calls them "Geojson files with
observation date". The 208,602 files total 1.6 TB. `tools/convert_dates.py` read each one once and:

- put the distinct dates, sorted, in each index row (`acquisition_dates`), with each date's
  share of the tile's polygon area (`acquisition_date_shares`), and set `start_datetime` and
  `end_datetime` to the first and last date;
- wrote every polygon to `dates/qk=<NN>/acquisition-dates.parquet` (1,355,056 rows), with
  the geometry simplified at 3e-5 degrees (about 3 m at the equator, under three 1.2 m
  pixels), topology preserved and made valid. The original GeoJSON stays linked on each
  row as the full-precision source, with its sha256.

## Quickstart

The CHMv2 tiles over São Paulo, with their image dates:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, acquisition_dates, assets.chm.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < -46.63 AND bbox.xmax > -46.63 AND bbox.ymin < -23.55 AND bbox.ymax > -23.55;
```

The image date under one point in São Paulo:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SELECT tile, acq_date
FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/dates/qk=21/acquisition-dates.parquet')
WHERE bbox.xmin < -46.63 AND bbox.xmax > -46.63 AND bbox.ymin < -23.55 AND bbox.ymax > -23.55
  AND ST_Contains(geometry, ST_Point(-46.63, -23.55));
```

Open a COG with GDAL, rasterio or a browser COG reader from its `href`: TGE's copy allows
anonymous range reads and sends CORS headers.

## Files

The observation-date GeoJSON files carry a sha256 multihash (`1220...`): this mirror read each one in full to convert it. Each COG has `file:size` from the bucket listing of TGE's copy, which matches Meta's for every tile. `file:checksum` is an MD5 multihash (`d50110...`) for the 162,152 tiles whose ETag in TGE's copy is a plain MD5, and is absent for the other 50,957, whose ETag is multipart. Where both copies have a plain-MD5 ETag, the build checks that they are equal.

| Partition | Tiles | Index file |
|---|---:|---|
| `qk=00` | 12,802 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=00/items.parquet) |
| `qk=01` | 9,927 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=01/items.parquet) |
| `qk=02` | 24,909 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=02/items.parquet) |
| `qk=03` | 19,401 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=03/items.parquet) |
| `qk=10` | 11,319 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=10/items.parquet) |
| `qk=11` | 16,346 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=11/items.parquet) |
| `qk=12` | 53,879 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=12/items.parquet) |
| `qk=13` | 33,644 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=13/items.parquet) |
| `qk=20` | 441 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=20/items.parquet) |
| `qk=21` | 12,319 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=21/items.parquet) |
| `qk=30` | 7,584 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=30/items.parquet) |
| `qk=31` | 10,538 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=31/items.parquet) |

## Suitable uses

- Tree canopy height at the scale of single trees, for the carbon and habitat studies the
  CHMv2 paper names.
- Finding the image date behind each pixel before comparing with other data.

## Not suitable for

- Change detection between dates: each tile is one model run over images of mixed dates.
- Statistics that treat 0 as no data: the [10 m README](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/README.md) says "Water is published as valid 0 m, not no-data."


## Styles

- **Mean canopy height** (`styles/canopy-height.json`, default): Mean canopy height from the overview, in bins of 0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25 and 25 m and more.
- **Year of the earliest source image** (`styles/first-image-year.json`): Tile footprints coloured by the year of the tile's earliest observation date: before 2010, 2010-2014, 2015-2016, 2017, 2018, 2019, and 2020 or later, with grey for tiles with no observation date.

## Columns of this index

Besides the shared columns:

| Column | Type | Description |
|---|---|---|
| `quadkey` | `string` | The tile's Web Mercator quadkey, the publisher's file name. Its length is the zoom level. |
| `gsd` | `double` | Pixel size of the linked rasters in metres (Web Mercator metres). |
| `acquisition_dates` | `list<string>` | The distinct `acq_date` values in the tile's observation-date GeoJSON, sorted, as ISO dates. Empty for a tile with no such file. |
| `acquisition_date_shares` | `list<double>` | For each date in `acquisition_dates`, its share of the tile's observation-date polygon area (planar degrees weighted by the cosine of latitude), rounded to 4 places. |
| `assets` | `struct` | `chm`: the canopy height COG (Byte, metres), in TGE's copy on Source Cooperative. `observation-dates`: the publisher's GeoJSON of observation-date polygons. Each has `href`, `type`, `roles`, `title`, `file:size`, and `file:checksum` where it is known (see the README). |

## License

CC BY 4.0. Attribute as "Meta and WRI, CC BY 4.0. Source imagery © 2016 Maxar (CHMv1) and Vantor (CHMv2)". Cite [CHMv2](https://arxiv.org/abs/2603.06382).
The [Canopy height (Meta and WRI)](../README.md) README covers the index layout, the columns every collection shares, and the full citations.
Contact: nissim@radiant.earth.
