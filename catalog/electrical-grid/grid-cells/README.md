# Electrical distribution grid cells, six African countries (2019)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

Meta's modelled medium-voltage electrical distribution grid for six African countries, from the six CSVs on [HDX](https://data.humdata.org/dataset/electricaldistributiongridmaps): 133,369 cells where the model places a grid line. Each CSV row is the centre of a Bing Maps tile at zoom 15 (about 1.2 km at the equator); this GeoParquet holds that tile as a polygon, with its quadkey and country. One item per country holds the same rows for that country.

## What the data shows

The [HDX record](https://data.humdata.org/dataset/electricaldistributiongridmaps) says: "Facebook has produced a model to help map global medium voltage (MV) grid infrastructure, i.e. the distribution lines which connect high-voltage transmission infrastructure to consumer-serving low-voltage distribution." Its methodology: "Building Electrical Grid Maps begins by taking monthly images from the VIIRS satellite, and creating a composite. We then apply a custom image processing filter to remove background and reflected light, and identify locations that consistently demonstrate night-time lighting. These then serve as a proxy for the existence of grid electricity. Using known electrical grids as templates based on data available from energydata.info, we employ a custom algorithm to connect the communities and infer grid paths based on their likelihood to follow roads, avoid water, and follow the shortest paths possible." And:
"current model accuracy is approximately 70% when compared to existing ground-truthed data". The record adds: "This project is no longer active and has been carried forward by others, mostly at the World Bank." See [Gridfinder](https://gridfinder.org/).

| Country | ISO | Cells |
|---|---|---:|
| Côte d'Ivoire | CIV | 22,856 |
| Democratic Republic of the Congo | COD | 16,740 |
| Malawi | MWI | 7,865 |
| Nigeria | NGA | 56,637 |
| Uganda | UGA | 10,243 |
| Zambia | ZMB | 19,028 |

Each CSV row is a point at the exact centre of a zoom-15 Bing Maps tile (the build checks
every one), and `grid` is 1 in every row. The HDX record says "Resolution: geotiff is provided at Bing Tile Level 20", but the CSV
file names say `_15` and the points sit on zoom-15 centres.

The GeoTIFFs hold the same cells on a grid in degrees, 133,369 cells of 1 in all:

| Country | Columns × rows | Cells of 1 |
|---|---|---:|
| Côte d'Ivoire | 540 × 572 | 22,856 |
| Democratic Republic of the Congo | 1686 × 1610 | 16,740 |
| Malawi | 276 × 706 | 7,865 |
| Nigeria | 1042 × 876 | 56,637 |
| Uganda | 497 × 464 | 10,243 |
| Zambia | 1043 × 900 | 19,028 |

The GeoTIFFs on HDX have no CRS. Their grid matches the CSV coordinates in degrees, so the
COGs declare EPSG:4326; the values (1, nodata -9999, Float32) are unchanged.

## Quickstart

Cells per country:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT country, count(*) AS cells
FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/grid-cells.parquet')
GROUP BY country ORDER BY cells DESC;
```

## Suitable uses

- A first estimate of where medium-voltage lines run, for electrification and energy access
  planning, where no utility data is open.

## Not suitable for

- Engineering or asset records: the lines are inferred from night lights and roads, with
  about 70% accuracy by the publisher's estimate, and date from 2019.


## Styles

- **Modelled grid cells** (`styles/cells.json`, default): Every cell in one red (#d62728), as in the thumbnail.
- **Grid cells by country** (`styles/country.json`): Each cell coloured by country: Côte d'Ivoire (CIV), Democratic Republic of the Congo (COD), Malawi (MWI), Nigeria (NGA), Uganda (UGA), Zambia (ZMB).

The publisher's bucket sends no CORS headers, so a web browser cannot read its files. The
styles draw the overview COG and the footprint tiles this catalog hosts.

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode). Attribute as "Data for Good at Meta, electrical distribution grid maps, CC BY 4.0".
Cite the HDX dataset, [Electrical Distribution Grid Maps](https://data.humdata.org/dataset/electricaldistributiongridmaps), by Data for Good at Meta (published as Facebook), and the model code at [many-to-many-dijkstra](https://github.com/facebookresearch/many-to-many-dijkstra).


Contact for this catalog: nissim@radiant.earth.
