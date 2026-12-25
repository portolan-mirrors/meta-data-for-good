# Meta Data for Good: canopy height, population and electrical grid

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/catalog.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

A Portolan catalog of three open datasets from Data for Good at Meta: the global canopy height maps made with the World Resources Institute (versions 1 and 2), the High Resolution Settlement Layer population maps made with CIESIN, and the modelled electrical distribution grid of six African countries. All are CC BY 4.0.

| Catalog | Holds | Docs |
|---|---|---|
| [Canopy height (Meta and WRI)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/catalog.json) | CHMv2 (213,109 tiles), its 10 m derivative, CHMv1 (56,145 tiles) and CHMv1 statistics | [README](canopy-height/README.md) |
| [Population density, HRSL (Meta and CIESIN)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/population-density/catalog.json) | Seven HRSL layers, 237 tiles each | [README](population-density/README.md) |
| [Electrical distribution grid maps, six African countries](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/catalog.json) | Grid cells as GeoParquet and PMTiles, and six COGs | [README](electrical-grid/README.md) |

## What this catalog hosts

The canopy height and HRSL files stay in Meta's public bucket on the Registry of Open Data
on AWS (`s3://dataforgood-fb-data`, us-east-1), except the CHMv2 COGs, which are linked in
[Taylor Geospatial Engine Labs' copy](https://source.coop/tge-labs/meta-chm-v2) on Source Cooperative because Meta's
bucket sends no CORS headers. This catalog links the files in place and hosts
STAC-GeoParquet indexes of every tile, overview COGs, footprint tiles, styles and
documentation, plus two conversions: the CHMv2 observation-date polygons and CHMv1's
acquisition-date raster. The electrical grid data comes from HDX and is converted in full.

## How this catalog stays current

A [weekly job](https://github.com/portolan-mirrors/meta-data-for-good/blob/main/.github/workflows/sync.yml) lists the publisher's prefixes,
TGE's copy of the CHMv2 tiles and the HDX record, and compares them with the state of the
last build. While TGE's copy lags Meta's bucket, it holds the CHMv2 collections back and
reports the lag as an issue. It rebuilds only the
collections whose files changed, and reports a new product or version as an issue rather
than adding it. See the [source repository](https://github.com/portolan-mirrors/meta-data-for-good#how-this-mirror-stays-current).

## License

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode), for all three datasets, as the AWS registry entries
and the HDX record state.

## Maintainer

[Portolan Mirrors](https://source.coop/portolan-mirrors/meta-data-for-good), nissim@radiant.earth. Report problems in the
[issue tracker](https://github.com/portolan-mirrors/meta-data-for-good/issues).
