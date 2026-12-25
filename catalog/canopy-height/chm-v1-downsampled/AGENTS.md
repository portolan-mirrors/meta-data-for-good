# Agent guide: Canopy height v1 (CHMv1), 1/4000 degree statistics

- Rasters: one stripped uint16 GeoTIFF per statistic, nodata 65535, EPSG:4326, 1/4000 degree.
- The partition key `lat_top` is the top-edge latitude (path only); the `lat_tile` column holds the same value.
- Related: `chm-v1`, the 1 m tiles these statistics summarise.

Rows per partition (`lat_top`):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT lat_top, count(*) AS tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=*/items.parquet', hive_partitioning = true)
GROUP BY lat_top ORDER BY lat_top;
```

<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/index/lat_top=*/items.parquet') WHERE assets.avg.href IS NULL OR assets.median.href IS NULL OR assets.p95.href IS NULL OR assets.stdev.href IS NULL OR assets.cover.href IS NULL OR assets.cover5m.href IS NULL OR assets.count.href IS NULL OR assets.count5m.href IS NULL OR assets.clouds.href IS NULL
-->

Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
