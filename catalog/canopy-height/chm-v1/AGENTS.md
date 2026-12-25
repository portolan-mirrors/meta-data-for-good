# Agent guide: Canopy height v1 (CHMv1), global, 1 m

- Rasters: Byte GeoTIFFs of canopy height in metres, EPSG:3857, `gsd` 1.19 m, stripped (not cloud-optimized): a window read costs one request per row.
- `assets.mask` is the cloud mask, false where the source image was cloudy.
- Tile dates come from the acquisition-date raster, hosted as the collection asset `acquisition-date`.
- Related: `chm-v1-downsampled` summarises these tiles; `chm-v2` supersedes them.

Rows per partition (`qk`):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT qk, count(*) AS tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1/index/qk=*/items.parquet', hive_partitioning = true)
GROUP BY qk ORDER BY qk;
```

<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1/index/qk=*/items.parquet') WHERE assets.chm.href IS NULL
-->

Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
