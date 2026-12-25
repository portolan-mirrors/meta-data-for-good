# Population density, HRSL (Meta and CIESIN)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/catalog.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

The [High Resolution Settlement Layer](https://registry.opendata.aws/dataforgood-fb-hrsl/) (HRSL) by Meta and CIESIN: people per 1 arc-second cell (about 30 m) where buildings are, in seven layers: total population, men, women, children under five, youth aged 15 to 24, elderly people aged 60 and over, and women aged 15 to 49. Each layer is a collection indexing the publisher's latest COG tiles.

| Collection | Holds | Docs |
|---|---|---|
| [High Resolution Settlement Layer: total population](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/collection.json) | 237 10-degree COGs of total population per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-general/README.md) · [agent guide](hrsl-general/AGENTS.md) |
| [High Resolution Settlement Layer: men](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-men/collection.json) | 237 10-degree COGs of men per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-men/README.md) · [agent guide](hrsl-men/AGENTS.md) |
| [High Resolution Settlement Layer: women](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-women/collection.json) | 237 10-degree COGs of women per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-women/README.md) · [agent guide](hrsl-women/AGENTS.md) |
| [High Resolution Settlement Layer: children under five](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-children-under-five/collection.json) | 237 10-degree COGs of children under five per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-children-under-five/README.md) · [agent guide](hrsl-children-under-five/AGENTS.md) |
| [High Resolution Settlement Layer: youth aged 15 to 24](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-youth-15-24/collection.json) | 237 10-degree COGs of youth aged 15 to 24 per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-youth-15-24/README.md) · [agent guide](hrsl-youth-15-24/AGENTS.md) |
| [High Resolution Settlement Layer: elderly people aged 60 and over](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-elderly-60-plus/collection.json) | 237 10-degree COGs of elderly people aged 60 and over per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-elderly-60-plus/README.md) · [agent guide](hrsl-elderly-60-plus/AGENTS.md) |
| [High Resolution Settlement Layer: women of reproductive age, 15 to 49](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-women-of-reproductive-age-15-49/collection.json) | 237 10-degree COGs of women of reproductive age, 15 to 49 per 1 arc-second cell, with a CSV of the same cells: 71 GB of COGs and CSVs | [README](hrsl-women-of-reproductive-age-15-49/README.md) · [agent guide](hrsl-women-of-reproductive-age-15-49/AGENTS.md) |

## Index layout

Each collection indexes the publisher's tiles as STAC-GeoParquet, Hive-partitioned on a key
that is in the path only (`lat_south`, the tile's south edge). Each row is one tile; its files are in `assets.<key>.href`. They stay in Meta's bucket (`dataforgood-fb-data`, us-east-1, anonymous range reads, no CORS). `datetime` is when Meta released the tile's file (its S3 LastModified time). It is not the population reference year, which the files do not give. There is no `start_datetime` or `end_datetime`.

The publisher's bucket sends no CORS headers, so a web browser cannot read its files. The styles draw the overview COGs and the footprint tiles this catalog hosts.

## Index columns

The columns every collection here shares (each collection README lists its own):

| Column | Type | Description |
|---|---|---|
| `type` | `string` | STAC object type, `Feature`. |
| `stac_version` | `string` | `1.1.0`. |
| `stac_extensions` | `list<string>` | The file and projection extensions. |
| `id` | `string` | The tile's id, unique in the collection: the quadkey where the publisher names tiles by quadkey (the CHM tiles, not chm-v1-downsampled), else `lat<±NN>_lon<±NNN>` from the latitude and longitude in the file name. |
| `geometry` | `geometry` | The tile footprint, a polygon in OGC:CRS84 longitude and latitude. |
| `bbox` | `struct<xmin, ymin, xmax, ymax>` | Bounding box of `geometry`, in degrees. Filter on it to skip row groups. |
| `collection` | `string` | The collection id. |
| `links` | `list<struct>` | One `collection` link to this collection's JSON. |
| `title` | `string` | A readable name for the tile. |
| `updated` | `timestamp` | When the publisher last wrote the tile's main file (the S3 LastModified time of the object), UTC. |
| `proj:code` | `string` | CRS of the linked rasters. |
| `datetime` | `timestamp` | When Meta released the tile's file (its S3 LastModified time). The population reference year is not given per file. |
| `hrsl:version` | `string` | The HRSL release of the tile, from the file name: `1.1`, or `1.5.<n>` for the 1.5 updates. |
| `lat_tile` | `int` | The latitude in the file name: the south edge of the 10-degree cell, before the publisher's trim to the data. |
| `lon_tile` | `int` | The longitude in the file name: the west edge of the 10-degree cell. |
| `assets` | `struct` | `data`: the COG (Float64, people per cell, nodata NaN). `csv`: the same cells as `latitude,longitude,<count>` rows, released in March 2023, where one exists. Each has `href`, `type`, `roles`, `title`, `file:size` and `file:checksum` (sha256 of the COG, md5 of the CSV where known). |

## What the data shows

The [AWS registry entry](https://registry.opendata.aws/dataforgood-fb-hrsl/) describes HRSL: "Population data for a selection of countries, allocated to 1 arcsecond blocks and provided in a combination of CSV and Cloud-optimized GeoTIFF files. This refines CIESIN’s Gridded Population of the World using machine learning models on high-resolution worldwide Maxar satellite imagery. CIESIN population counts aggregated from worldwide census data are allocated to blocks where imagery appears to contain buildings." Cells with no
building are NaN, not 0. See Meta's [methodology page](https://dataforgood.facebook.com/dfg/docs/methodology-high-resolution-population-density-maps).

The publisher adds each new release of a tile beside the older ones (`v1/`, `v1.5/`) and
lists releases in its [release feed](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/rss_feed.xml); `-latest.vrt` mosaics one file per
area, and each layer indexes that VRT's tiles. Every COG is hashed (sha256 in
`file:checksum`). All seven layers have the same tiles, releases and partitions: 237 tiles, by release 1.1 (81), 1.5.1 (36), 1.5.2 (35), 1.5.3 (22), 1.5.4 (30), 1.5.5 (15), 1.5.6 (5), 1.5.7 (6), 1.5.8 (3), 1.5.9 (1), 1.5.10 (3).

| Partition | Tiles |
|---|---:|
| `lat_south=-60` | 3 |
| `lat_south=-50` | 5 |
| `lat_south=-40` | 8 |
| `lat_south=-30` | 15 |
| `lat_south=-20` | 22 |
| `lat_south=-10` | 27 |
| `lat_south=0` | 25 |
| `lat_south=10` | 27 |
| `lat_south=20` | 26 |
| `lat_south=30` | 22 |
| `lat_south=40` | 22 |
| `lat_south=50` | 18 |
| `lat_south=60` | 11 |
| `lat_south=70` | 6 |

Each partition's index is `<layer>/index/lat_south=<N>/items.parquet`.

## Suitable uses

- Micro-planning for vaccination and disaster response, at settlement scale.
- Weighting other data by where people live.

## Not suitable for

- Change over time: each area is one release, and releases differ in date by area.
- Areas with no buildings visible in the imagery, which hold no people in these layers.

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode).
The [AWS registry entry](https://github.com/awslabs/open-data-registry/blob/main/datasets/dataforgood-fb-hrsl.yaml) asks for this citation:

> Meta and Center for International Earth Science Information Network - CIESIN - Columbia University. 2022. High Resolution Settlement Layer (HRSL). Source imagery for HRSL © 2016 Maxar.

