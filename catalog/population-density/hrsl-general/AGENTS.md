# Agent guide: High Resolution Settlement Layer: total population

- Counts total population per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/population/`.
- Over New Caledonia's box the CSVs hold 285,491.0 people, as the COGs do (see README.md).
- Related: the six other layers split this total by sex and age.

The tile over Delhi:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 77.21 AND bbox.xmax > 77.21 AND bbox.ymin < 28.61 AND bbox.ymax > 28.61;
```

<!-- Every row links its data file(s), so a row without one disproves the claim.
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=*/items.parquet') WHERE assets.data.href IS NULL
-->

Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
