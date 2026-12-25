#!/usr/bin/env python3
"""Write electrical-grid/{grid-cells,grid-rasters}/items.parquet: the six country
items of each that tools/make_catalog.py generates, as STAC-GeoParquet, into the staging tree,
with every href made absolute (published URLs).

Run after tools/record_assets.py has recorded the country COGs, and run
record_assets.py again afterwards so the collection gets this file's checksum.

    python tools/build_grid_index.py DATA_DIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urljoin

import stac_geoparquet.arrow as sga

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_catalog as M  # noqa: E402


def absolute(coll: str, cid: str, item: dict) -> dict:
    """The item with every relative href made absolute: in the index they would
    otherwise resolve beside items.parquet, not beside the item's JSON."""
    base = f"{M.T.PUBLIC}/electrical-grid/{coll}/{cid}/"
    item = json.loads(json.dumps(item))
    for obj in [*item["links"], *item["assets"].values()]:
        if "://" not in obj["href"]:
            obj["href"] = urljoin(base, obj["href"])
    item["links"].append({"rel": "self", "href": urljoin(base, f"{cid}.json"),
                          "type": "application/geo+json"})
    return item


def main() -> None:
    data = Path(sys.argv[1])
    specs = M.make_grid()
    for coll in ("grid-cells", "grid-rasters"):
        items = [absolute(coll, cid, item) for cid, item in M.grid_items(coll, specs[coll])]
        dest = data / "electrical-grid" / coll / "items.parquet"
        dest.parent.mkdir(parents=True, exist_ok=True)
        table = sga.parse_stac_items_to_arrow(items).read_all()
        sga.to_parquet(table, dest, compression="zstd")
        print(f"{dest}: {table.num_rows} items")


if __name__ == "__main__":
    main()
