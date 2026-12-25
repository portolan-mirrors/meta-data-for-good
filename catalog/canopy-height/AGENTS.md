# Agent guide: Canopy height (Meta and WRI)

Use `chm-v2` for current 1 m canopy height (cloud-optimized, with per-tile dates), `chm-v2-10m` for regional or global work, `chm-v1` only to compare with the 2024 release, and `chm-v1-downsampled` for CHMv1 canopy cover statistics.

- Each index is STAC-GeoParquet, Hive-partitioned on the key the collection guide names (in
  the path only). Read all partitions with the s3:// glob; over HTTPS, name one partition
  at a time.
- Each row is one publisher tile. Its files are in `assets.<key>.href`. The CHMv2 COGs are in Taylor Geospatial Engine Labs' copy on Source Cooperative (anonymous range reads, CORS). Every other file stays in Meta's bucket (`dataforgood-fb-data`, us-east-1, anonymous range reads, no CORS).
- Filter on `bbox` first: it skips row groups.
- `datetime` is null; use `start_datetime` and `end_datetime`, the span of the source image dates. Where `dated` is false the tile has no observation date and carries the collection's whole span.
- Column list: `table:columns` in each collection.json, or the tables in the READMEs.

Each collection's AGENTS.md has its own facts and queries.
