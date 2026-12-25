# High Resolution Settlement Layer: total population

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

An index of the 237 tiles of the [High Resolution Settlement Layer](https://registry.opendata.aws/dataforgood-fb-hrsl/) (HRSL) layer for total population, by Meta and CIESIN: the estimated number of people in each 1 arc-second cell (about 30 m) where imagery shows buildings, as Float64 cloud-optimized GeoTIFFs of about 10 by 10 degrees in EPSG:4326. The rows are the tiles that the publisher's `hrsl_general-latest.vrt` mosaic lists, so each is the newest release of its area, and link each COG and its CSV where they sit in Meta's AWS bucket.

## What the data shows

The [AWS registry entry](https://registry.opendata.aws/dataforgood-fb-hrsl/) describes HRSL: "Population data for a selection of countries, allocated to 1 arcsecond blocks and provided in a combination of CSV and Cloud-optimized GeoTIFF files. This refines CIESIN’s Gridded Population of the World using machine learning models on high-resolution worldwide Maxar satellite imagery. CIESIN population counts aggregated from worldwide census data are allocated to blocks where imagery appears to contain buildings." Cells with no
building are NaN, not 0. See Meta's [methodology page](https://dataforgood.facebook.com/dfg/docs/methodology-high-resolution-population-density-maps).

The publisher adds each new release of a tile beside the older ones (`v1/`, `v1.5/`) and
lists releases in its [release feed](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/rss_feed.xml); `-latest.vrt` mosaics one file per
area. The 237 rows here are the VRT's tiles. By
release: 1.1 (81), 1.5.1 (36), 1.5.2 (35), 1.5.3 (22), 1.5.4 (30), 1.5.5 (15), 1.5.6 (5), 1.5.7 (6), 1.5.8 (3), 1.5.9 (1), 1.5.10 (3). 237 rows also link a CSV of the same cells.

Every COG is hashed (sha256 in `file:checksum`).

## Check: a zonal sum against the CSV

The COGs and the March 2023 CSVs agree. Over New Caledonia's bounding box (163.5 to 168.3 E,
22.8 to 19.4 S), the sum of the latest VRT's pixels, read with rasterio, is 285,491.0 people
in 102,532 cells (the comment gives the output):

```python
import rasterio, numpy as np
from rasterio.windows import from_bounds
url = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt"
with rasterio.open("/vsicurl/" + url) as r:
    a = r.read(1, window=from_bounds(163.5, -22.8, 168.3, -19.4, transform=r.transform))
print(round(float(np.nansum(a)), 1), int(np.count_nonzero(~np.isnan(a))))  # 285491.0 102532
```

The CSV rows of the same box give the same total:

```sql
SELECT count(*) AS cells, round(sum(population), 1) AS people
FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-30_lon_160.csv',
               'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-20_lon_160.csv'])
WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4;
```

It returns 102,532 cells and 285,491.0 people. The older per-country CSVs
(`csv/month=2019-06/`) are an earlier release and do not match the current COGs: for New
Caledonia they hold 104,920 cells and 263,118 people.

```sql
SELECT count(*) AS cells, round(sum(population)) AS people
FROM read_csv('https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/csv/month=2019-06/country=NCL/type=total_population/NCL_total_population.csv.gz');
```

<!-- The stated totals: a row here disproves them.
SELECT * FROM (
  SELECT count(*) AS cells, round(sum(population), 1) AS people
  FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-30_lon_160.csv',
                 'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-20_lon_160.csv'])
  WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
WHERE cells <> 102532 OR people IS DISTINCT FROM 285491.0
UNION ALL
SELECT * FROM (
  SELECT count(*) AS cells, round(sum(population)) AS people
  FROM read_csv('https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/csv/month=2019-06/country=NCL/type=total_population/NCL_total_population.csv.gz'))
WHERE cells <> 104920 OR people IS DISTINCT FROM 263118
-->

## Quickstart

The tile that holds Lagos, and its release:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog, assets.csv.href AS csv
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 3.4 AND bbox.xmax > 3.4 AND bbox.ymin < 6.45 AND bbox.ymax > 6.45;
```

## Files

| Partition | Tiles | Index file |
|---|---:|---|
| `lat_south=-10` | 27 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=-10/items.parquet) |
| `lat_south=-20` | 22 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=-20/items.parquet) |
| `lat_south=-30` | 15 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=-30/items.parquet) |
| `lat_south=-40` | 8 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=-40/items.parquet) |
| `lat_south=-50` | 5 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=-50/items.parquet) |
| `lat_south=-60` | 3 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=-60/items.parquet) |
| `lat_south=0` | 25 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=0/items.parquet) |
| `lat_south=10` | 27 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=10/items.parquet) |
| `lat_south=20` | 26 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=20/items.parquet) |
| `lat_south=30` | 22 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=30/items.parquet) |
| `lat_south=40` | 22 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=40/items.parquet) |
| `lat_south=50` | 18 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=50/items.parquet) |
| `lat_south=60` | 11 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=60/items.parquet) |
| `lat_south=70` | 6 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=70/items.parquet) |

## Suitable uses

- Micro-planning for vaccination, cash transfers and disaster response, at settlement scale.
- Weighting other data by where people live.

## Not suitable for

- Change over time: each area is one release, and releases differ in date by area.
- Areas with no buildings visible in the imagery, which hold no people in these layers.


## Styles

- **Total population per km²** (`styles/density.json`, default): From the overview, in bins of under 10, 10-25, 25-50, 50-100, 100-250, 250-500, 500-1,000, 1,000-2,500 and 2,500 and more people per km².
- **HRSL release of each tile** (`styles/release.json`): Tile footprints coloured by release: 1.1 (2021) or a 1.5 update (2021 to 2023).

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
| `updated` | `string` | When the publisher last wrote the tile's main file (the S3 LastModified time of the object), UTC. |
| `proj:code` | `string` | CRS of the linked rasters. |
| `datetime` | `timestamp` | When Meta released the tile's file (its S3 LastModified time). The population reference year is not given per file. |
| `hrsl:version` | `string` | The HRSL release of the tile, from the file name: `1.1`, or `1.5.<n>` for the 1.5 updates. |
| `lat_tile` | `int` | The latitude in the file name: the south edge of the 10-degree cell, before the publisher's trim to the data. |
| `lon_tile` | `int` | The longitude in the file name: the west edge of the 10-degree cell. |
| `assets` | `struct` | `data`: the COG (Float64, people per cell, nodata NaN). `csv`: the same cells as `latitude,longitude,<count>` rows, released in March 2023, where one exists. Each has `href`, `type`, `roles`, `title`, `file:size` and `file:checksum` (sha256 of the COG, md5 of the CSV where known). |

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode). Attribute as "Meta and CIESIN, HRSL, CC BY 4.0. Source imagery © 2016 Maxar".
The [AWS registry entry](https://github.com/awslabs/open-data-registry/blob/main/datasets/dataforgood-fb-hrsl.yaml) asks for this citation:

> Meta and Center for International Earth Science Information Network - CIESIN - Columbia University. 2022. High Resolution Settlement Layer (HRSL). Source imagery for HRSL © 2016 Maxar.


Contact for this catalog: nissim@radiant.earth.
