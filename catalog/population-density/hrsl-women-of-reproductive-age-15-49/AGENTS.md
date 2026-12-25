# Agent guide: High Resolution Settlement Layer: women of reproductive age, 15 to 49

- Counts women of reproductive age, 15 to 49 per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/women_of_reproductive_age_15_49/`.
- Over New Caledonia's box the CSVs hold 75,965.3 women of reproductive age, 15 to 49 (see README.md).
- Related: `hrsl-general` holds the total population.

The tile over Addis Ababa:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-women-of-reproductive-age-15-49/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 38.74 AND bbox.xmax > 38.74 AND bbox.ymin < 9.03 AND bbox.ymax > 9.03;
```

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT round(100 * (SELECT sum(women_of_reproductive_age_15_49) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
       / (SELECT sum(women) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women/women_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women/women_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 1) AS pct_of_women;
```



Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
