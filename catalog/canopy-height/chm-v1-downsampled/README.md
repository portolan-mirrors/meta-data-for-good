# Canopy height v1 (CHMv1), 1/4000 degree statistics

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

An index of Meta's downsampled CHMv1 products: 365 tiles of 10 by 10 degrees in EPSG:4326, each with nine uint16 GeoTIFFs at 1/4000 degree (about 28 m): the mean, median, 95th percentile and standard deviation of canopy height in centimetres, the share and the count of canopy over 1 m and over 5 m, and a cloud mask. The GeoTIFFs are not cloud-optimized. The rows link them where they sit in Meta's AWS bucket.

## What the data shows

The publisher's [readme.txt](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/readme.txt) describes these "Downsampled datasets": uint16,
no-data 65535, at 1/4000 degree, file names giving the top-left corner. It warns that "The
downsampling procedure introduces systematic effects in the data due to the smearing-out of
small length-scale peaks and troughs in the high resolution canopy height map."

Seven tiles are named and georeferenced at 180 to 190 E, the same ground as 180 to 170 W.
Their footprints are written at 180 to 170 W. The GeoTIFFs are stripped, not cloud-optimized.

## Quickstart

The nine statistics of the tile over the central Amazon:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, assets.p95.href AS p95, assets.cover.href AS cover
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin <= -60 AND bbox.xmax > -60 AND bbox.ymin < -3 AND bbox.ymax >= -3;
```

## Files

Each linked file has `file:size` from the publisher's bucket listing. `file:checksum` is an MD5 multihash (`d50110...`) where the object's S3 ETag is a plain MD5, and is absent where the ETag is multipart, because the bucket is in us-east-1 and this mirror did not read terabytes across regions to hash them.

| Partition | Tiles | Index file |
|---|---:|---|
| `lat_top=-10` | 26 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=-10/items.parquet) |
| `lat_top=-20` | 23 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=-20/items.parquet) |
| `lat_top=-30` | 16 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=-30/items.parquet) |
| `lat_top=-40` | 9 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=-40/items.parquet) |
| `lat_top=-50` | 7 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=-50/items.parquet) |
| `lat_top=0` | 29 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=0/items.parquet) |
| `lat_top=10` | 28 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=10/items.parquet) |
| `lat_top=20` | 31 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=20/items.parquet) |
| `lat_top=30` | 27 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=30/items.parquet) |
| `lat_top=40` | 25 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=40/items.parquet) |
| `lat_top=50` | 27 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=50/items.parquet) |
| `lat_top=60` | 34 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=60/items.parquet) |
| `lat_top=70` | 34 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=70/items.parquet) |
| `lat_top=80` | 32 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=80/items.parquet) |
| `lat_top=90` | 17 | [items.parquet](https://data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=90/items.parquet) |


## Styles

- **95th-percentile canopy height** (`styles/canopy-height.json`, default): From the overview, in bins of 0-1, 1-3, 3-5, 5-10, 10-15, 15-20, 20-25 and 25 m and more.
- **Year of the earliest source image** (`styles/first-image-year.json`): Tile footprints coloured by the first year in the acquisition-date raster: before 2010, 2010-2014, 2015-2016, 2017, 2018, 2019, and 2020 or later, with grey for tiles with no observation date.

The publisher's bucket sends no CORS headers, so a web browser cannot read its files. The
styles draw the overview COG and the footprint tiles this catalog hosts.

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode). Attribute as "Meta and WRI, CC BY 4.0. Source imagery © 2016 Maxar (CHMv1) and Vantor (CHMv2)".
The AWS registry entries ask for these citations:

> Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM © 2016 Vantor.

> Meta and World Resources Institute (WRI) - 2024. High Resolution Canopy Height Maps (CHM). Source imagery for CHM © 2016 Maxar.

The papers:

> Brandt, J., Yi, S., Tolan, J., Li, X., Potapov, P., Ertel, J., Spore, J., Vo, H. V., Ramamonjisoa, M., Labatut, P., Bojanowski, P. and Couprie, C. (2026). CHMv2: Improvements in Global Canopy Height Mapping using DINOv3. arXiv:2603.06382.

> Tolan, J., Yang, H.-I., Nosarzewski, B., Couairon, G., Vo, H. V., Brandt, J., Spore, J., Majumdar, S., Haziza, D., Vamaraju, J., Moutakanni, T., Bojanowski, P., Johns, T., White, B., Tiecke, T. and Couprie, C. (2024). Very high resolution canopy height maps from RGB imagery using self-supervised vision transformer and convolutional decoder trained on aerial lidar. Remote Sensing of Environment, 300, 113888.


Contact for this catalog: nissim@radiant.earth.
