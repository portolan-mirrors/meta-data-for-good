#!/usr/bin/env python3
"""Unit test of tools/build_index.py's partition writer, with no network.

Every partition of an index must share one Parquet schema (portolan check
PTL-DAT-014), even where one partition's tiles all lack an optional asset and
another's first tile lacks it. Each file holds its own ids, in order.

Run: python3 tests/test_partitions.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import pyarrow.parquet as pq
    import build_index  # noqa: E402
except ImportError as exc:  # the build tools need pyarrow and stac-geoparquet
    print(f"skip: {exc}")
    raise SystemExit(0)


def item(iid: str, mask: bool) -> dict:
    x = float(int(iid[1:]))
    assets = {"chm": {"href": f"https://example.org/{iid}.tif", "type": "image/tiff",
                      "roles": ["data"], "file:size": 10}}
    if mask:
        assets["mask"] = {"href": f"https://example.org/{iid}.msk", "type": "image/tiff",
                          "roles": ["data-mask"], "file:size": 5, "file:checksum": "1220ab"}
    return {"type": "Feature", "stac_version": "1.1.0", "stac_extensions": [], "id": iid,
            "collection": "t", "bbox": [x, 0.0, x + 1, 1.0],
            "geometry": {"type": "Polygon", "coordinates": [[[x, 0], [x + 1, 0], [x + 1, 1],
                                                              [x, 1], [x, 0]]]},
            "properties": {"datetime": "2020-01-01T00:00:00Z"}, "links": [],
            "assets": assets}


errors: list[str] = []
# Partition a: no mask anywhere. Partition b: the first tile lacks it, the next has it.
items = [item("a1", False), item("a2", False), item("b1", False), item("b2", True)]
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    build_index.write_partitions(items, "p", lambda r: r["id"][0], out, "c", "t")
    fa, fb = (out / "c" / "index" / f"p={v}" / "items.parquet" for v in "ab")
    if pq.read_schema(fa) != pq.read_schema(fb):
        errors.append("partitions a and b have different schemas")
    for f, ids in ((fa, ["a1", "a2"]), (fb, ["b1", "b2"])):
        t = pq.read_table(f)
        if t["id"].to_pylist() != ids:
            errors.append(f"{f.parent.name}: ids {t['id'].to_pylist()}, expected {ids}")
    masks = [a["mask"] for a in pq.read_table(fb)["assets"].to_pylist()]
    if masks[0] is not None or masks[1] is None:
        errors.append(f"p=b masks: {masks}")

for e in errors:
    print(f"FAIL: {e}")
print(f"{'FAIL' if errors else 'OK'}: partition schemas ({len(errors)} errors)")
raise SystemExit(1 if errors else 0)
