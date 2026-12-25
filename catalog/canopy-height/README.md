# Canopy height (Meta and WRI)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/catalog.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

Meta and the World Resources Institute's global canopy height maps at about 1 m: [version 2](https://registry.opendata.aws/dataforgood-fb-forestsv2/) (CHMv2, 2026), its 10 m derivative, [version 1](https://registry.opendata.aws/dataforgood-fb-forests/) (CHMv1, 2024) and CHMv1's 1/4000 degree statistics. The tiles stay in Meta's AWS bucket; each collection indexes them as STAC-GeoParquet and adds an overview and styles.

| Collection | Holds | Docs |
|---|---|---|
| [Canopy height v2 (CHMv2), global, 1 m](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/collection.json) | 213,109 canopy height COGs at about 1.2 m, quadkey zoom 10, 23.8 TB, with per-tile observation dates | [README](chm-v2/README.md) · [agent guide](chm-v2/AGENTS.md) |
| [Canopy height v2 (CHMv2), 10 m mean and 95th percentile](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/collection.json) | 4,376 quadkey zoom-7 tiles, each a mean and a p95 COG at about 9.6 m, 1.5 TB | [README](chm-v2-10m/README.md) · [agent guide](chm-v2-10m/AGENTS.md) |
| [Canopy height v1 (CHMv1), global, 1 m](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1/collection.json) | 56,145 canopy height GeoTIFFs at about 1.2 m, quadkey zoom 9, 16.0 TB, with cloud masks and observation dates | [README](chm-v1/README.md) · [agent guide](chm-v1/AGENTS.md) |
| [Canopy height v1 (CHMv1), 1/4000 degree statistics](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/collection.json) | 365 10-degree tiles, each with nine statistics of the 1 m map at 1/4000 degree, 769 GB | [README](chm-v1-downsampled/README.md) · [agent guide](chm-v1-downsampled/AGENTS.md) |

The AWS registry entries ask for these citations:

> Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM © 2016 Vantor.

> Meta and World Resources Institute (WRI) - 2024. High Resolution Canopy Height Maps (CHM). Source imagery for CHM © 2016 Maxar.

The papers:

> Brandt, J., Yi, S., Tolan, J., Li, X., Potapov, P., Ertel, J., Spore, J., Vo, H. V., Ramamonjisoa, M., Labatut, P., Bojanowski, P. and Couprie, C. (2026). CHMv2: Improvements in Global Canopy Height Mapping using DINOv3. arXiv:2603.06382.

> Tolan, J., Yang, H.-I., Nosarzewski, B., Couairon, G., Vo, H. V., Brandt, J., Spore, J., Majumdar, S., Haziza, D., Vamaraju, J., Moutakanni, T., Bojanowski, P., Johns, T., White, B., Tiecke, T. and Couprie, C. (2024). Very high resolution canopy height maps from RGB imagery using self-supervised vision transformer and convolutional decoder trained on aerial lidar. Remote Sensing of Environment, 300, 113888.

