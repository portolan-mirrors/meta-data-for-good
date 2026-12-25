# Agent guide: Canopy height v1 (CHMv1), 1/4000 degree statistics

Every claim here is quoted from a source or measured from the data.

- The index is STAC-GeoParquet, Hive-partitioned on `lat_top` (in the path only). Read all
  partitions with the s3:// glob below; over HTTPS, name one partition at a time.
- Each row is one publisher tile. Its files are in `assets.<key>.href` and stay in Meta's
  bucket (`dataforgood-fb-data`, us-east-1, anonymous reads, no CORS).
- Filter on `bbox` first: it skips row groups.
- `datetime` is null; use `start_datetime` and `end_datetime`, the span of the source image dates. Where `dated` is false the tile has no observation date and carries the collection's whole span.

Count the rows of every partition:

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

See [README.md](README.md) for the columns, quirks and more queries.
