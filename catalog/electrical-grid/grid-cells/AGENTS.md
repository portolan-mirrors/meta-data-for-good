# Agent guide: Electrical distribution grid cells, six African countries (2019)

- CRS: OGC:CRS84. Join key: `quadkey` (zoom 15); `country` is ISO 3166-1 alpha-3.

```sql
INSTALL httpfs; LOAD httpfs;
SELECT country, quadkey FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/grid-cells.parquet')
WHERE bbox.xmin < 7.5 AND bbox.xmax > 7.4 AND bbox.ymin < 9.1 AND bbox.ymax > 9.0;
```

<!-- Every CSV row has grid = 1; any other value disproves the claim.
SELECT grid FROM read_parquet('https://data.source.coop/portolan-mirrors/meta-data-for-good/electrical-grid/grid-cells/grid-cells.parquet') WHERE grid <> 1
-->

Shared notes for the grid: [../AGENTS.md](../AGENTS.md).
