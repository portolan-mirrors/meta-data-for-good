# Agent guide: High Resolution Settlement Layer: women

- Counts women per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/women/`.
- Over New Caledonia's box the CSVs hold 140,756.7 women (see README.md).
- Related: `hrsl-general` holds the total population.

The tile over Nairobi:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-women/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 36.82 AND bbox.xmax > 36.82 AND bbox.ymin < -1.29 AND bbox.ymax > -1.29;
```

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT round(sum(women) FILTER (WHERE longitude BETWEEN 166.3 AND 166.6
         AND latitude BETWEEN -22.35 AND -22.15), 1) AS noumea_box,
       round(sum(women), 1) AS all_women
FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women/women_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women/women_lat_-20_lon_160.csv'])
WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4;
```



Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
