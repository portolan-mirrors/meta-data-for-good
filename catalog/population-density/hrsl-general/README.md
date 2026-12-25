# High Resolution Settlement Layer: total population

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

The estimated number of people (total population) in each 1 arc-second cell (about 30 m) where imagery shows buildings: the 237 newest Float64 COG tiles of this [HRSL](https://registry.opendata.aws/dataforgood-fb-hrsl/) layer by Meta and CIESIN, as `hrsl_general-latest.vrt` lists them, linked in Meta's AWS bucket with their CSVs.

## This layer

Each pixel is the estimated number of people (total population) in its 1 arc-second cell. The six other layers split this total by sex and age. The CSV
twin of each tile is under [`demographic_csvs/population/`](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/),
and [`hrsl_general-latest.vrt`](https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt) mosaics the 237 tiles
indexed here.

## Check: a zonal sum against the CSV

The COGs and the March 2023 CSVs agree. Over New Caledonia's bounding box (163.5 to 168.3 E,
22.8 to 19.4 S), the sum of the latest VRT's pixels, read with rasterio, is 285,491.0 people
in 102,532 cells (the comment gives the output):

```python
import rasterio, numpy as np
from rasterio.windows import from_bounds
url = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt"
with rasterio.open("/vsicurl/" + url) as r:
    a = r.read(1, window=from_bounds(163.5, -22.8, 168.3, -19.4, transform=r.transform))
print(round(float(np.nansum(a)), 1), int(np.count_nonzero(~np.isnan(a))))  # 285491.0 102532
```

The CSV rows of the same box give the same total:

```sql
SELECT count(*) AS cells, round(sum(population), 1) AS people
FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-30_lon_160.csv',
               'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-20_lon_160.csv'])
WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4;
```

It returns 102,532 cells and 285,491.0 people. The older per-country CSVs
(`csv/month=2019-06/`) are an earlier release and do not match the current COGs: for New
Caledonia they hold 104,920 cells and 263,118 people.

```sql
SELECT count(*) AS cells, round(sum(population)) AS people
FROM read_csv('https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/csv/month=2019-06/country=NCL/type=total_population/NCL_total_population.csv.gz');
```

<!-- The stated totals: a row here disproves them.
SELECT * FROM (
  SELECT count(*) AS cells, round(sum(population), 1) AS people
  FROM read_csv(['https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-30_lon_160.csv',
                 'https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/demographic_csvs/population/population_lat_-20_lon_160.csv'])
  WHERE longitude BETWEEN 163.5 AND 168.3 AND latitude BETWEEN -22.8 AND -19.4)
WHERE cells <> 102532 OR people IS DISTINCT FROM 285491.0
UNION ALL
SELECT * FROM (
  SELECT count(*) AS cells, round(sum(population)) AS people
  FROM read_csv('https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/csv/month=2019-06/country=NCL/type=total_population/NCL_total_population.csv.gz'))
WHERE cells <> 104920 OR people IS DISTINCT FROM 263118
-->

## Quickstart

The tile that holds Delhi, with its release and CSV:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "hrsl:version", assets.data.href AS cog, assets.csv.href AS csv
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good/population-density/hrsl-general/index/lat_south=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin < 77.21 AND bbox.xmax > 77.21 AND bbox.ymin < 28.61 AND bbox.ymax > 28.61;
```


## Styles

- **Total population per km²** (`styles/density.json`, default): From the overview, in bins of under 10, 10-25, 25-50, 50-100, 100-250, 250-500, 500-1,000, 1,000-2,500 and 2,500 and more people per km².
- **HRSL release of each tile** (`styles/release.json`): Tile footprints coloured by release: 1.1 (2021) or a 1.5 update (2021 to 2023).

## License

CC BY 4.0. Attribute as "Meta and CIESIN, HRSL, CC BY 4.0. Source imagery © 2016 Maxar". Cite HRSL as the [AWS registry entry](https://github.com/awslabs/open-data-registry/blob/main/datasets/dataforgood-fb-hrsl.yaml) asks.
The [Population density, HRSL (Meta and CIESIN)](../README.md) README covers the index layout, the columns every layer shares, the releases, and the full citation.
Contact: nissim@radiant.earth.
