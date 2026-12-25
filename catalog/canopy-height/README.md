# Canopy height (Meta and WRI)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/catalog.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

Meta and the World Resources Institute's global canopy height maps at about 1 m: [version 2](https://registry.opendata.aws/dataforgood-fb-forestsv2/) (CHMv2, 2026), its 10 m derivative, [version 1](https://registry.opendata.aws/dataforgood-fb-forests/) (CHMv1, 2024) and CHMv1's 1/4000 degree statistics. The tiles stay in Meta's AWS bucket, except the CHMv2 COGs, which are linked in Taylor Geospatial Engine Labs' copy on Source Cooperative; each collection indexes them as STAC-GeoParquet and adds an overview and styles.

| Collection | Holds | Docs |
|---|---|---|
| [Canopy height v2 (CHMv2), global, 1 m](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2/collection.json) | 213,109 canopy height COGs at about 1.2 m, quadkey zoom 10, 23.8 TB, with per-tile observation dates | [README](chm-v2/README.md) · [agent guide](chm-v2/AGENTS.md) |
| [Canopy height v2 (CHMv2), 10 m mean and 95th percentile](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v2-10m/collection.json) | 4,376 quadkey zoom-7 tiles, each a mean and a p95 COG at about 9.6 m, 1.5 TB | [README](chm-v2-10m/README.md) · [agent guide](chm-v2-10m/AGENTS.md) |
| [Canopy height v1 (CHMv1), global, 1 m](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1/collection.json) | 56,145 canopy height GeoTIFFs at about 1.2 m, quadkey zoom 9, 16.0 TB, with cloud masks and observation dates | [README](chm-v1/README.md) · [agent guide](chm-v1/AGENTS.md) |
| [Canopy height v1 (CHMv1), 1/4000 degree statistics](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/canopy-height/chm-v1-downsampled/collection.json) | 365 10-degree tiles, each with eight statistics of the 1 m map and a cloud mask at 1/4000 degree, 769 GB | [README](chm-v1-downsampled/README.md) · [agent guide](chm-v1-downsampled/AGENTS.md) |

## Index layout

Each collection indexes the publisher's tiles as STAC-GeoParquet, Hive-partitioned on a key
that is in the path only (`qk`, the first two quadkey digits, or `lat_top` for chm-v1-downsampled). Each row is one tile; its files are in `assets.<key>.href`. The CHMv2 COGs are in Taylor Geospatial Engine Labs' copy on Source Cooperative (anonymous range reads, CORS). Every other file stays in Meta's bucket (`dataforgood-fb-data`, us-east-1, anonymous range reads, no CORS). `datetime` is null; use `start_datetime` and `end_datetime`, the span of the source image dates. Where `dated` is false the tile has no observation date and carries the collection's whole span.

The publisher's bucket sends no CORS headers, so a web browser cannot read its files. The styles draw the overview COGs and the footprint tiles this catalog hosts.

## Index columns

The columns every collection here shares (each collection README lists its own):

| Column | Type | Description |
|---|---|---|
| `type` | `string` | STAC object type, `Feature`. |
| `stac_version` | `string` | `1.1.0`. |
| `stac_extensions` | `list<string>` | The file and projection extensions. |
| `id` | `string` | The tile's id, unique in the collection: the quadkey where the publisher names tiles by quadkey (the CHM tiles, not chm-v1-downsampled), else `lat<±NN>_lon<±NNN>` from the latitude and longitude in the file name. |
| `geometry` | `geometry` | The tile footprint, a polygon in OGC:CRS84 longitude and latitude. |
| `bbox` | `struct<xmin, ymin, xmax, ymax>` | Bounding box of `geometry`, in degrees. Filter on it to skip row groups. |
| `collection` | `string` | The collection id. |
| `links` | `list<struct>` | One `collection` link to this collection's JSON. |
| `title` | `string` | A readable name for the tile. |
| `datetime` | `timestamp` | Null in this collection except where stated; the dates are in `start_datetime` and `end_datetime`. |
| `start_datetime` | `timestamp` | Start of the dates the tile covers, UTC. |
| `end_datetime` | `timestamp` | End of the dates the tile covers, UTC. |
| `updated` | `timestamp` | When the publisher last wrote the tile's main file (the S3 LastModified time of the object), UTC. |
| `proj:code` | `string` | CRS of the linked rasters. |
| `dated` | `boolean` | True where the tile has its own observation dates. False where it has none, and `start_datetime` and `end_datetime` hold the collection's whole span. |


## License and citation

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode).
The AWS registry entries ask for these citations:

> Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM © 2016 Vantor.

> Meta and World Resources Institute (WRI) - 2024. High Resolution Canopy Height Maps (CHM). Source imagery for CHM © 2016 Maxar.

The papers:

> Brandt, J., Yi, S., Tolan, J., Li, X., Potapov, P., Ertel, J., Spore, J., Vo, H. V., Ramamonjisoa, M., Labatut, P., Bojanowski, P. and Couprie, C. (2026). CHMv2: Improvements in Global Canopy Height Mapping using DINOv3. arXiv:2603.06382.

> Tolan, J., Yang, H.-I., Nosarzewski, B., Couairon, G., Vo, H. V., Brandt, J., Spore, J., Majumdar, S., Haziza, D., Vamaraju, J., Moutakanni, T., Bojanowski, P., Johns, T., White, B., Tiecke, T. and Couprie, C. (2024). Very high resolution canopy height maps from RGB imagery using self-supervised vision transformer and convolutional decoder trained on aerial lidar. Remote Sensing of Environment, 300, 113888.

