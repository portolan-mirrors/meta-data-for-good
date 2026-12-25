# Agent guide: Population density, HRSL (Meta and CIESIN)

Use `hrsl-general` for total population; the other six collections split it by sex and age. Every layer has the same tile grid and file names, so a query written for one runs on the others with the collection id changed.

- Each index is STAC-GeoParquet, Hive-partitioned on the key the collection guide names (in
  the path only). Read all partitions with the s3:// glob; over HTTPS, name one partition
  at a time.
- Each row is one publisher tile. Its files are in `assets.<key>.href`. They stay in Meta's bucket (`dataforgood-fb-data`, us-east-1, anonymous range reads, no CORS).
- Filter on `bbox` first: it skips row groups.
- `datetime` is when Meta released the tile's file (its S3 LastModified time). It is not the population reference year, which the files do not give. There is no `start_datetime` or `end_datetime`.
- Column list: `table:columns` in each collection.json, or the tables in the READMEs.

Each collection's AGENTS.md has its own facts and queries.
