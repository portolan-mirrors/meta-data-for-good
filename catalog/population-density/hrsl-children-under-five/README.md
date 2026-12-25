# High Resolution Settlement Layer: children under five

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-children-under-five/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

The estimated number of children under five in each 1 arc-second cell (about 30 m) where imagery shows buildings: the 237 newest Float64 COG tiles of this [HRSL](https://registry.opendata.aws/dataforgood-fb-hrsl/) layer by Meta and CIESIN, as `hrsl_children_under_five-latest.vrt` lists them, linked in Meta's AWS bucket with their CSVs.

## This layer

Each pixel is the estimated number of children under five in its 1 arc-second cell. [hrsl-general](../hrsl-general/README.md) is the total population; it also has the zonal-sum check against the CSVs. The CSV
twin of each tile is under [`demographic_csvs/children_under_five/`](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/),
and [`hrsl_children_under_five-latest.vrt`](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_children_under_five/hrsl_children_under_five-latest.vrt) mosaics the 237 tiles
indexed here.

## New Caledonia, from the CSVs

The child-woman ratio, children under five per woman aged 15 to 49, is 0.303 over New Caledonia's box (23,028.2 children, 75,965.3 women). This layer's CSV rows there sum to 23,028.2 children under five. The box is the one
`hrsl-general` checks against its COGs.

```sql
INSTALL httpfs; LOAD httpfs;
SELECT round((SELECT sum(children_under_five) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
       / (SELECT sum(women_of_reproductive_age_15_49) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 3) AS child_woman_ratio;
```

<!-- The stated figures: a row here disproves them (a NULL counts as a row).
SELECT * FROM (SELECT round((SELECT sum(children_under_five) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
       / (SELECT sum(women_of_reproductive_age_15_49) FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/women_of_reproductive_age_15_49/women_of_reproductive_age_15_49_lat_-20_lon_160.csv'])
   WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4), 3) AS child_woman_ratio) WHERE (child_woman_ratio <> 0.303) IS NOT FALSE
-->

<!-- This layer's stated total: a row here disproves it.
SELECT * FROM (SELECT round(sum(children_under_five), 1) AS total FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-30_lon_160.csv',
                'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/children_under_five/children_under_five_lat_-20_lon_160.csv'])
  WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4) WHERE total IS DISTINCT FROM 23028.2
-->

## Quickstart

The tile that holds Dhaka, with its release and CSV:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog, assets.csv.href AS csv
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-children-under-five/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 90.41 AND bbox.xmax > 90.41 AND bbox.ymin < 23.81 AND bbox.ymax > 23.81;
```


## Styles

- **Children under five per km²** (`styles/density.json`, default): From the overview, in bins of under 10, 10-25, 25-50, 50-100, 100-250, 250-500, 500-1,000, 1,000-2,500 and 2,500 and more people per km².
- **HRSL release of each tile** (`styles/release.json`): Tile footprints coloured by release: 1.1 (2021) or a 1.5 update (2021 to 2023).

## License

CC BY 4.0. Attribute as "Meta and CIESIN, HRSL, CC BY 4.0. Source imagery © 2016 Maxar". Cite HRSL as the [AWS registry entry](https://github.com/awslabs/open-data-registry/blob/main/datasets/dataforgood-fb-hrsl.yaml) asks.
The [Population density, HRSL (Meta and CIESIN)](../README.md) README covers the index layout, the columns every layer shares, the releases, and the full citation.
Contact: nissim@radiant.earth.
