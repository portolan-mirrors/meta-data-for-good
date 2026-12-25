#!/usr/bin/env python3
"""Write electrical-grid/grid-rasters/items.parquet: the six country items that
tools/make_catalog.py generates, as STAC-GeoParquet, into the staging tree.

Run after tools/record_assets.py has recorded the country COGs, and run
record_assets.py again afterwards so the collection gets this file's checksum.

    python tools/build_grid_index.py DATA_DIR
"""
from __future__ import annotations

import sys
from pathlib import Path

import stac_geoparquet.arrow as sga

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_catalog as M  # noqa: E402


def main() -> None:
    data = Path(sys.argv[1])
    c = M.make_grid()["grid-rasters"]
    items = [item for _cid, item in M.grid_items(c)]
    dest = data / "electrical-grid" / "grid-rasters" / "items.parquet"
    dest.parent.mkdir(parents=True, exist_ok=True)
    table = sga.parse_stac_items_to_arrow(items).read_all()
    sga.to_parquet(table, dest, compression="zstd")
    print(f"{dest}: {table.num_rows} items")


if __name__ == "__main__":
    main()
