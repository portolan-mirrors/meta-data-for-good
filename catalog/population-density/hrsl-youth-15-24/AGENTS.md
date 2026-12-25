# Agent guide: High Resolution Settlement Layer: youth aged 15 to 24

- Counts youth aged 15 to 24 per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/youth_15_24/`.
- Over New Caledonia's box the CSVs hold 46,561.9 youth aged 15 to 24 (see README.md).
- Related: `hrsl-general` holds the total population.

The tile over Mexico City:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-youth-15-24/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < -99.13 AND bbox.xmax > -99.13 AND bbox.ymin < 19.43 AND bbox.ymax > 19.43;
```

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT count(*) AS cells, round(max(youth_15_24), 2) AS max_per_cell
FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/youth_15_24/youth_15_24_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/youth_15_24/youth_15_24_lat_-20_lon_160.csv'])
WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4;
```



Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
