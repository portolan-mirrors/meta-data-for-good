# Agent guide: High Resolution Settlement Layer: elderly people aged 60 and over

- Counts elderly people aged 60 and over per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/elderly_60_plus/`.
- Over New Caledonia's box the CSVs hold 31,438.4 elderly people aged 60 and over (see README.md).
- Related: `hrsl-general` holds the total population.

The tile over Rome:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-elderly-60-plus/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 12.5 AND bbox.xmax > 12.5 AND bbox.ymin < 41.9 AND bbox.ymax > 41.9;
```

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT round((SELECT sum(elderly_60_plus) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/elderly_60_plus/elderly_60_plus_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/elderly_60_plus/elderly_60_plus_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
       / (SELECT sum(children_under_five) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 3) AS elderly_per_child;
```



Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
