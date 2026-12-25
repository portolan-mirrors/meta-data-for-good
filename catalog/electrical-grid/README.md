# Electrical distribution grid maps, six African countries

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/catalog.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

Meta's [modelled medium-voltage electrical distribution grid](https://data.humdata.org/dataset/electricaldistributiongridmaps) for Côte d'Ivoire, the Democratic Republic of the Congo, Malawi, Nigeria, Uganda and Zambia, released in 2019 on HDX. This catalog converts the CSVs to GeoParquet and PMTiles and the GeoTIFFs to COGs.

| Collection | Holds | Docs |
|---|---|---|
| [Electrical distribution grid cells, six African countries (2019)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/collection.json) | 133,369 zoom-15 cells (about 1.2 km) on a modelled grid line | [README](grid-cells/README.md) · [agent guide](grid-cells/AGENTS.md) |
| [Electrical distribution grid rasters, six African countries (2019)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-rasters/collection.json) | Six country rasters of the modelled grid, as COGs | [README](grid-rasters/README.md) · [agent guide](grid-rasters/AGENTS.md) |

## What the data shows

The [HDX record](https://data.humdata.org/dataset/electricaldistributiongridmaps) says: "Facebook has produced a model to help map global medium voltage (MV) grid infrastructure, i.e. the distribution lines which connect high-voltage transmission infrastructure to consumer-serving low-voltage distribution." Its methodology: "Building Electrical Grid Maps begins by taking monthly images from the VIIRS satellite, and creating a composite. We then apply a custom image processing filter to remove background and reflected light, and identify locations that consistently demonstrate night-time lighting. These then serve as a proxy for the existence of grid electricity. Using known electrical grids as templates based on data available from energydata.info, we employ a custom algorithm to connect the communities and infer grid paths based on their likelihood to follow roads, avoid water, and follow the shortest paths possible." And:
"current model accuracy is approximately 70% when compared to existing ground-truthed data". The record adds: "This project is no longer active and has been carried forward by others, mostly at the World Bank." See [Gridfinder](https://gridfinder.org/).

## Suitable uses

- A first estimate of where medium-voltage lines run, for electrification and energy access
  planning, where no utility data is open.

## Not suitable for

- Engineering or asset records: the lines are inferred from night lights and roads, with
  about 70% accuracy by the publisher's estimate, and date from 2019.

This catalog hosts the converted files itself, with CORS, so a web browser can read them.

## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode).
Cite the HDX dataset, [Electrical Distribution Grid Maps](https://data.humdata.org/dataset/electricaldistributiongridmaps), by Data for Good at Meta (published as Facebook), and the model code at [many-to-many-dijkstra](https://github.com/facebookresearch/many-to-many-dijkstra).

