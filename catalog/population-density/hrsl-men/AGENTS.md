# Agent guide: High Resolution Settlement Layer: men

- Counts men per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/men/`.
- Over New Caledonia's box the CSVs hold 144,734.3 men (see README.md).
- Related: `hrsl-general` holds the total population.

The tile over Lagos:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-men/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 3.4 AND bbox.xmax > 3.4 AND bbox.ymin < 6.45 AND bbox.ymax > 6.45;
```

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT round((SELECT sum(men) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/men/men_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/men/men_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 1) AS men,
       round((SELECT sum(women) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women/women_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women/women_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 1) AS women,
       round((SELECT sum(population) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 1) AS total;
```



Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
