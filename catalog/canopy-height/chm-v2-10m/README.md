# Canopy height v2 (CHMv2), 10 m mean and 95th percentile

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

An index of Meta's 10 m derivative of [CHMv2](https://registry.opendata.aws/dataforgood-fb-forestsv2/): 4,376 Web Mercator quadkey tiles at zoom 7, each with two uint8 cloud-optimized GeoTIFFs of canopy height in metres at about 9.55 m per pixel, the mean and the 95th percentile of the 1 m map. Meta made them from the 1 m tiles' internal overviews. The rows link the COGs where they sit in Meta's AWS bucket.

## What the data shows

The publisher's [README](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/README.md) says the tiles were made "by reading GDAL overview index 2 of each source tile and mosaicking 8x8 children into each level-7 tile".
It warns: "This is MEAN canopy height. CHMv1's derivative band is p95." and
"Water is published as valid 0 m, not no-data." It also says "The source model predicts a near-constant ~10 m over polar ice and snow", so mask high latitudes for global
statistics.

`start_datetime` and `end_datetime` span the observation dates of the 1 m tiles inside each
tile; 92 tiles have no dated 1 m tile inside and carry the full span.

## Quickstart

The 10 m tiles over the Congo Basin, largest p95 file first:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, assets.mean.href AS mean_cog, assets.p95."file:size" AS p95_bytes
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 24 AND bbox.xmax > 14 AND bbox.ymin < 2 AND bbox.ymax > -4
ORDER BY p95_bytes DESC LIMIT 5;
```

## Files

Each linked COG or GeoTIFF has `file:size` from the publisher's bucket listing. `file:checksum` is an MD5 multihash (`d50110...`) where the object's S3 ETag is a plain MD5, and is absent where the ETag is multipart, because the bucket is in us-east-1 and this mirror did not read terabytes across regions to hash them.

| Partition | Tiles | Index file |
|---|---:|---|
| `qk=00` | 280 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=00/items.parquet) |
| `qk=01` | 204 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=01/items.parquet) |
| `qk=02` | 470 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=02/items.parquet) |
| `qk=03` | 438 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=03/items.parquet) |
| `qk=10` | 277 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=10/items.parquet) |
| `qk=11` | 318 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=11/items.parquet) |
| `qk=12` | 932 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=12/items.parquet) |
| `qk=13` | 684 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=13/items.parquet) |
| `qk=20` | 77 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=20/items.parquet) |
| `qk=21` | 235 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=21/items.parquet) |
| `qk=30` | 165 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=30/items.parquet) |
| `qk=31` | 296 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=31/items.parquet) |


## Styles

- **Mean canopy height** (`styles/mean.json`, default): The 10 m mean, from the overview, in bins of 0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25 and 25 m and more.
- **95th-percentile canopy height** (`styles/p95.json`): The 10 m p95, from the second overview, in bins of 0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25 and 25 m and more.
- **Year of the earliest source image** (`styles/first-image-year.json`): Tile footprints coloured by the earliest observation year of the 1 m tiles inside: before 2010, 2010-2014, 2015-2016, 2017, 2018, 2019, and 2020 or later, with grey for tiles with no observation date.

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
| `assets` | `struct` | `mean` and `p95`: the two COGs (uint8, metres, nodata 255), with `href`, `type`, `roles`, `title`, `file:size` and, where known, `file:checksum`. |

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode). Attribute as "Meta and WRI, CC BY 4.0. Source imagery © 2016 Maxar (CHMv1) and Vantor (CHMv2)".
The AWS registry entries ask for these citations:

> Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM © 2016 Vantor.

> Meta and World Resources Institute (WRI) - 2024. High Resolution Canopy Height Maps (CHM). Source imagery for CHM © 2016 Maxar.

The papers:

> Brandt, J., Yi, S., Tolan, J., Li, X., Potapov, P., Ertel, J., Spore, J., Vo, H. V., Ramamonjisoa, M., Labatut, P., Bojanowski, P. and Couprie, C. (2026). CHMv2: Improvements in Global Canopy Height Mapping using DINOv3. arXiv:2603.06382.

> Tolan, J., Yang, H.-I., Nosarzewski, B., Couairon, G., Vo, H. V., Brandt, J., Spore, J., Majumdar, S., Haziza, D., Vamaraju, J., Moutakanni, T., Bojanowski, P., Johns, T., White, B., Tiecke, T. and Couprie, C. (2024). Very high resolution canopy height maps from RGB imagery using self-supervised vision transformer and convolutional decoder trained on aerial lidar. Remote Sensing of Environment, 300, 113888.


Contact for this catalog: nissim@radiant.earth.
