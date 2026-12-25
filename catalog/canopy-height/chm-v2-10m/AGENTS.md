# Agent guide: Canopy height v2 (CHMv2), 10 m mean and 95th percentile

- Rasters: two COGs per row, `assets.mean` and `assets.p95`, EPSG:3857, `gsd` 9.55 m.
- `id` is a zoom-7 quadkey; the CHMv2 tiles inside it have quadkeys that start with it.
- Related: `chm-v2`, the 1 m tiles these were derived from.

Rows per partition (`qk`):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT qk, count(*) AS tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=*/items.parquet', hive_partitioning = true)
GROUP BY qk ORDER BY qk;
```

<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/index/qk=*/items.parquet') WHERE assets.mean.href IS NULL OR assets.p95.href IS NULL
-->

Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
