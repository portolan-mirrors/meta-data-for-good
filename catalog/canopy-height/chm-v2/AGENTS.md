# Agent guide: Canopy height v2 (CHMv2), global, 1 m

- Rasters: Byte COGs of canopy height in metres, EPSG:3857, `gsd` 1.19 m, linked in Taylor Geospatial Engine Labs' copy on Source Cooperative (`https://data.source.coop/tge-labs/meta-chm-v2/chm/<quadkey>.tif`), which sends CORS headers. Meta's original bucket does not.
- Observation dates: `acquisition_dates` per row; the polygons are in `dates/qk=<NN>/acquisition-dates.parquet`, whose `tile` is the index `id` and `NN` its first two digits.
- Related: `chm-v2-10m`, whose `id` is the first seven digits of a CHMv2 quadkey.

Rows per partition (`qk`):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT qk, count(*) AS tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=*/items.parquet', hive_partitioning = true)
GROUP BY qk ORDER BY qk;
```

<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=*/items.parquet') WHERE assets.chm.href IS NULL
-->

Observation-date polygons, one partition per quadkey prefix:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT acq_date, count(*) AS polygons
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/dates/qk=*/acquisition-dates.parquet')
GROUP BY acq_date ORDER BY polygons DESC LIMIT 5;
```

Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
