# Agent guide: High Resolution Settlement Layer: children under five

- Counts children under five per 1 arc-second cell: Float64 COGs, EPSG:4326, NaN where there is no building.
- `assets.csv` is the same tile as CSV, from `demographic_csvs/children_under_five/`.
- Over New Caledonia's box the CSVs hold 23,028.2 children under five (see README.md).
- Related: `hrsl-general` holds the total population.

The tile over Dhaka:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-children-under-five/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 90.41 AND bbox.xmax > 90.41 AND bbox.ymin < 23.81 AND bbox.ymax > 23.81;
```

The New Caledonia figure, from this layer's CSVs:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT round((SELECT sum(children_under_five) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
       / (SELECT sum(women_of_reproductive_age_15_49) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 3) AS child_woman_ratio;
```



Index layout: [../AGENTS.md](../AGENTS.md). Shared columns: [../README.md](../README.md). Quirks and more queries:
[README.md](README.md).
