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

## Columns of this index

Besides the shared columns:

| Column | Type | Description |
|---|---|---|
| `quadkey` | `string` | The tile's Web Mercator quadkey, the publisher's file name. Its length is the zoom level. |
| `gsd` | `double` | Pixel size of the linked rasters in metres (Web Mercator metres). |
| `assets` | `struct` | `mean` and `p95`: the two COGs (uint8, metres, nodata 255), with `href`, `type`, `roles`, `title`, `file:size` and, where known, `file:checksum`. |

## License

CC BY 4.0. Attribute as "Meta and WRI, CC BY 4.0. Source imagery © 2016 Maxar (CHMv1) and Vantor (CHMv2)". Cite [CHMv2](https://arxiv.org/abs/2603.06382).
The [Canopy height (Meta and WRI)](../README.md) README covers the index layout, the columns every collection shares, and the full citations.
Contact: nissim@radiant.earth.
