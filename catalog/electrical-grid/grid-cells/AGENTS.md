# Agent guide: Electrical distribution grid cells, six African countries (2019)

Every claim here is quoted from a source or measured from the data.

- CRS: OGC:CRS84 for the GeoParquet; EPSG:4326 for the COGs (assigned by this mirror; the
  source GeoTIFFs declare none).
- Join key: `quadkey` (zoom 15) in the cells; `country` (ISO 3166-1 alpha-3) everywhere.
- The data is a 2019 model output, not a utility record.

```sql
INSTALL httpfs; LOAD httpfs;
SELECT country, quadkey FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/grid-cells.parquet')
WHERE bbox.xmin < 7.5 AND bbox.xmax > 7.4 AND bbox.ymin < 9.1 AND bbox.ymax > 9.0;
```

<!-- Every CSV row has grid = 1, so a row with another value disproves the claim.
SELECT grid FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/grid-cells.parquet') WHERE grid <> 1
-->
