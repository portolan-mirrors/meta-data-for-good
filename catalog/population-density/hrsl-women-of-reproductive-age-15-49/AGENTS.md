# Agent guide: High Resolution Settlement Layer: women of reproductive age, 15 to 49

Every claim here is quoted from a source or measured from the data.

- The index is STAC-GeoParquet, Hive-partitioned on `lat_south` (in the path only). Read all
  partitions with the s3:// glob below; over HTTPS, name one partition at a time.
- Each row is one publisher tile. Its files are in `assets.<key>.href` and stay in Meta's
  bucket (`dataforgood-fb-data`, us-east-1, anonymous reads, no CORS).
- Filter on `bbox` first: it skips row groups.
- `datetime` is when Meta released the tile's file (its S3 LastModified time). It is not the population reference year, which the files do not give. There is no `start_datetime` or `end_datetime`.

Count the rows of every partition:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT lat_south, count(*) AS tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-women-of-reproductive-age-15-49/index/lat_south=*/items.parquet', hive_partitioning = true)
GROUP BY lat_south ORDER BY lat_south;
```

<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-women-of-reproductive-age-15-49/index/lat_south=*/items.parquet') WHERE assets.data.href IS NULL
-->

See [README.md](README.md) for the columns, quirks and more queries.
