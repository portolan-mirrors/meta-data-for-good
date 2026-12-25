# Canopy height v2 (CHMv2), global, 1 m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

An index of the 213,109 tiles of Meta and WRI's [global canopy height map, version 2](https://registry.opendata.aws/dataforgood-fb-forestsv2/) (CHMv2), released in 2026. Each tile is a Web Mercator quadkey tile at zoom 10, a Byte cloud-optimized GeoTIFF of canopy height in metres at about 1.19 m per pixel. The rows link the COGs and the publisher's per-tile observation-date GeoJSON where they sit in Meta's AWS bucket, and give each tile's satellite image dates. This catalog also converts the observation-date polygons to GeoParquet. The index is split into Hive partitions by the first two digits of the quadkey.

## What the data shows

The [CHMv2 paper](https://arxiv.org/abs/2603.06382) says: "Here we present CHMv2, a global, meter-resolution canopy height map derived from high-resolution optical satellite imagery using a depth-estimation model built on DINOv3 and trained against ALS canopy height models." Each pixel is a predicted canopy
height in metres (Byte). The [AWS registry entry](https://registry.opendata.aws/dataforgood-fb-forestsv2/) credits the source imagery
to Vantor.

Every tile has a footprint in the publisher's `tiles.geojson` and a COG in the bucket
(213,109 of each). 208,602 tiles also have an observation-date GeoJSON;
the other 4,507 carry the full date span of the collection,
2002-03-08 to 2020-08-31, and an empty `acquisition_dates` list.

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

Open a COG with GDAL or rasterio from its `href`; the bucket allows anonymous range reads.

## Files

The observation-date GeoJSON files carry a sha256 multihash (`1220...`): this mirror read each one in full to convert it. Each linked COG or GeoTIFF has `file:size` from the publisher's bucket listing. `file:checksum` is an MD5 multihash (`d50110...`) where the object's S3 ETag is a plain MD5, and is absent where the ETag is multipart, because the bucket is in us-east-1 and this mirror did not read terabytes across regions to hash them.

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

- Tree canopy height at the scale of single trees, for carbon, habitat, wildfire fuel and
  urban heat studies.
- Finding the image date behind each pixel before comparing with other data.

## Not suitable for

- Change detection between dates: each tile is one model run over images of mixed dates.
- Statistics that treat 0 as no data: the [10 m README](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/README.md) says "Water is published as valid 0 m, not no-data."


## Styles

- **Mean canopy height** (`styles/canopy-height.json`, default): Mean canopy height from the overview, in bins of 0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25 and 25 m and more.
- **Year of the earliest source image** (`styles/first-image-year.json`): Tile footprints coloured by the year of the tile's earliest observation date: before 2010, 2010-2014, 2015-2016, 2017, 2018, 2019, and 2020 or later, with grey for tiles with no observation date.

The publisher's bucket sends no CORS headers, so a web browser cannot read its files. The styles draw the overview COG and the footprint tiles this catalog hosts.

## Index columns

| Column | Type | Description |
|---|---|---|
| `type` | `string` | STAC object type, `Feature`. |
| `stac_version` | `string` | `1.1.0`. |
| `stac_extensions` | `list<string>` | The file and projection extensions. |
| `id` | `string` | The tile's id, unique in the collection: its quadkey for the CHM tiles, else `lat<±NN>_lon<±NNN>` from the latitude and longitude in the file name. |
| `geometry` | `geometry` | The tile footprint, a polygon in OGC:CRS84 longitude and latitude. |
| `bbox` | `struct<xmin, ymin, xmax, ymax>` | Bounding box of `geometry`, in degrees. Filter on it to skip row groups. |
| `collection` | `string` | The collection id. |
| `links` | `list<struct>` | One `collection` link to this collection's JSON. |
| `title` | `string` | A readable name for the tile. |
| `datetime` | `timestamp` | Null in this collection except where stated; the dates are in `start_datetime` and `end_datetime`. |
| `start_datetime` | `timestamp` | Start of the dates the tile covers, UTC. |
| `end_datetime` | `timestamp` | End of the dates the tile covers, UTC. |
| `updated` | `string` | When the publisher last wrote the tile's main file (the S3 LastModified time of the object), UTC. |
| `proj:code` | `string` | CRS of the linked rasters. |
| `quadkey` | `string` | The tile's Web Mercator quadkey, the publisher's file name. Its length is the zoom level. |
| `gsd` | `double` | Pixel size of the linked rasters in metres (Web Mercator metres). |
| `dated` | `boolean` | True where the tile has its own observation dates. False where it has none, and `start_datetime` and `end_datetime` hold the collection's whole span. |
| `acquisition_dates` | `list<string>` | The distinct `acq_date` values in the tile's observation-date GeoJSON, sorted, as ISO dates. Empty for a tile with no such file. |
| `acquisition_date_shares` | `list<double>` | For each date in `acquisition_dates`, its share of the tile's observation-date polygon area (planar degrees weighted by the cosine of latitude), rounded to 4 places. |
| `assets` | `struct` | `chm`: the canopy height COG (Byte, metres). `observation-dates`: the publisher's GeoJSON of observation-date polygons. Each has `href`, `type`, `roles`, `title`, `file:size`, and `file:checksum` where it is known (see the README). |

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode). Attribute as "Meta and WRI, CC BY 4.0. Source imagery © 2016 Maxar (CHMv1) and Vantor (CHMv2)".
The AWS registry entries ask for these citations:

> Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM © 2016 Vantor.

> Meta and World Resources Institute (WRI) - 2024. High Resolution Canopy Height Maps (CHM). Source imagery for CHM © 2016 Maxar.

The papers:

> Brandt, J., Yi, S., Tolan, J., Li, X., Potapov, P., Ertel, J., Spore, J., Vo, H. V., Ramamonjisoa, M., Labatut, P., Bojanowski, P. and Couprie, C. (2026). CHMv2: Improvements in Global Canopy Height Mapping using DINOv3. arXiv:2603.06382.

> Tolan, J., Yang, H.-I., Nosarzewski, B., Couairon, G., Vo, H. V., Brandt, J., Spore, J., Majumdar, S., Haziza, D., Vamaraju, J., Moutakanni, T., Bojanowski, P., Johns, T., White, B., Tiecke, T. and Couprie, C. (2024). Very high resolution canopy height maps from RGB imagery using self-supervised vision transformer and convolutional decoder trained on aerial lidar. Remote Sensing of Environment, 300, 113888.


Contact for this catalog: nissim@radiant.earth.
