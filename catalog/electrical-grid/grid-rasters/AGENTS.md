# Agent guide: Electrical distribution grid rasters, six African countries (2019)

- CRS: EPSG:4326, assigned by this mirror (the source GeoTIFFs declare none).
- Values: 1 on a modelled line, nodata -9999, Float32. `country` is ISO 3166-1 alpha-3.

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, assets.data.href FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-rasters/items.parquet') ORDER BY id;
```

Shared notes for the grid: [../AGENTS.md](../AGENTS.md).
