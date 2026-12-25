# Electrical distribution grid rasters, six African countries (2019)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-rasters/collection.json) · [Source repository](https://github.com/portolan-mirrors/meta-data-for-good) · [Report a problem](https://github.com/portolan-mirrors/meta-data-for-good/issues) · [Hosting repository](https://source.coop/portolan-mirrors/meta-data-for-good)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. Its queries were run against the
> published files.

The six zipped GeoTIFFs of Meta's modelled electrical distribution grid on [HDX](https://data.humdata.org/dataset/electricaldistributiongridmaps), one item per country, rewritten as cloud-optimized GeoTIFFs. A cell is 1 where the model places a medium-voltage line and nodata elsewhere.

## The rasters

| Country | Columns × rows | Cells of 1 |
|---|---|---:|
| Côte d'Ivoire | 540 × 572 | 22,856 |
| Democratic Republic of the Congo | 1686 × 1610 | 16,740 |
| Malawi | 276 × 706 | 7,865 |
| Nigeria | 1042 × 876 | 56,637 |
| Uganda | 497 × 464 | 10,243 |
| Zambia | 1043 × 900 | 19,028 |

The GeoTIFFs on HDX have no CRS. Their grid matches the CSV coordinates in degrees, so the
COGs declare EPSG:4326; the values (1 on a modelled line, nodata -9999, Float32) are
unchanged. They are a raster form of the same model output as `grid-cells`.

## Quickstart

Count Malawi's grid cells with rasterio (the comment gives the output):

```python
import rasterio, numpy as np
url = "https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-rasters/malawi/malawi.tif"
with rasterio.open(url) as r:
    print(r.crs, r.width, r.height, int(np.count_nonzero(r.read(1) == 1)))  # EPSG:4326 276 706 7865
```


## Styles

- **Modelled grid cells** (`styles/grid.json`, default): The overview: red where a cell has a modelled grid line.

## License

CC BY 4.0. Attribute as "Data for Good at Meta, electrical distribution grid maps, CC BY 4.0". Cite the [HDX dataset](https://data.humdata.org/dataset/electricaldistributiongridmaps).
The [Electrical distribution grid maps, six African countries](../README.md) README covers the HDX methodology, the suitable uses and the full citation; the grid-cells columns are in `table:columns` in its collection.json.
Contact: nissim@radiant.earth.
