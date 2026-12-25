# Agent guide: Meta Data for Good

Every claim here is quoted from a source or measured from the data.

- Three subcatalogs: `canopy-height`, `population-density`, `electrical-grid`. Each has an
  AGENTS.md that says which collection to use.
- Tiled collections are STAC-GeoParquet indexes, Hive-partitioned. Read them with DuckDB:
  `SET s3_region = 'us-west-2'` and the `s3://us-west-2.opendata.source.coop/...` glob each
  collection guide gives. Over HTTPS, read one partition at a time.
- CHMv2 COGs are in TGE's copy on Source Cooperative
  (`https://data.source.coop/tge-labs/meta-chm-v2/chm/`): anonymous range reads and CORS.
- The other linked rasters are in `s3://dataforgood-fb-data` (us-east-1): anonymous reads and
  range requests work; browsers are blocked (no CORS).

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS chmv2_tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/index/qk=*/items.parquet');
```
