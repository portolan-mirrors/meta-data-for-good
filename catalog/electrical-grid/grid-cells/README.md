# Electrical distribution grid cells, six African countries (2019)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

Meta's modelled medium-voltage electrical distribution grid for six African countries, from the six CSVs on [HDX](https://data.humdata.org/dataset/electricaldistributiongridmaps): 133,369 cells where the model places a grid line. Each CSV row is the centre of a Bing Maps tile at zoom 15 (about 1.2 km at the equator); this GeoParquet holds that tile as a polygon, with its quadkey and country. One item per country holds the same rows for that country.

## The cells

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
file names say `_15` and the points sit on zoom-15 centres. `grid-cells.parquet` holds every
country; each country item links its own file.

## Quickstart

Cells per country:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT country, count(*) AS cells
FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/grid-cells.parquet')
GROUP BY country ORDER BY cells DESC;
```


## Styles

- **Modelled grid cells** (`styles/cells.json`, default): Every cell in one red (#d62728), as in the thumbnail.
- **Grid cells by country** (`styles/country.json`): Each cell coloured by country: Côte d'Ivoire (CIV), Democratic Republic of the Congo (COD), Malawi (MWI), Nigeria (NGA), Uganda (UGA), Zambia (ZMB).

## License

CC BY 4.0. Attribute as "Data for Good at Meta, electrical distribution grid maps, CC BY 4.0". Cite the [HDX dataset](https://data.humdata.org/dataset/electricaldistributiongridmaps).
The [Electrical distribution grid maps, six African countries](../README.md) README covers the HDX methodology, the suitable uses and the full citation; the grid-cells columns are in `table:columns` in its collection.json.
Contact: nissim@radiant.earth.
