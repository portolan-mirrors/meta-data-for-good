#!/usr/bin/env python3
"""Unit tests of the CHMv2 observation-date partition writer, with no network
beyond DuckDB's spatial extension.

- convert_dates.polygonal keeps every polygon, through nested collections, and
  nothing else.
- build_dates.write keeps polygons, drops rows with none, declares the types it
  wrote, a covering bbox and the file bbox, and splits row groups.
- The same rows in another order write the same bytes.
- A partition with no polygon left is not written.
- v2_batches.normalize drops dates whose share is 0.

Run: python3 tests/test_build_dates.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import pyarrow as pa
    import pyarrow.parquet as pq
    import shapely
    import build_dates  # noqa: E402
    from convert_dates import polygonal  # noqa: E402
    from v2_batches import normalize  # noqa: E402
except ImportError as exc:  # the build tools need duckdb, pyarrow and shapely
    print(f"skip: {exc}")
    raise SystemExit(0)

errors: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        errors.append(msg)


sq = shapely.box(0, 0, 1, 1)
sq2 = shapely.box(2, 2, 3, 3)
line = shapely.LineString([(5, 5), (6, 6)])
nested = shapely.GeometryCollection([shapely.GeometryCollection([sq2, line]), line])
check(polygonal(nested).equals(shapely.MultiPolygon([sq2])), "nested polygon lost")
check(polygonal(line).is_empty, "a line kept as area")
check(polygonal(shapely.MultiPolygon([sq, sq2])).area == 2, "multipolygon parts lost")

D = dt.date(2020, 1, 1)
geoms = [sq, shapely.GeometryCollection([sq2, line]), line, nested,
         shapely.GeometryCollection([line]), shapely.box(10, -5, 11, 4), shapely.Polygon()]
table = pa.table({"tile": ["a", "a", "b", "b", "c", "c", "c"],
                  "acq_date": pa.array([D] * 7, pa.date32()),
                  "geometry": [shapely.to_wkb(g) for g in geoms]})

with tempfile.TemporaryDirectory() as tmp:
    build_dates.ROW_GROUP_ROWS = 2
    f1, f2 = Path(tmp, "1", "x.parquet"), Path(tmp, "2", "x.parquet")
    s1 = build_dates.write(table, f1)
    s2 = build_dates.write(table.take(list(range(6, -1, -1))), f2)
    check(s1 is not None and s1["rows"] == 4, f"kept rows: {s1}")
    check(s1 is not None and s1["tiles"] == 3, f"tiles: {s1}")
    check(s1 == s2, "row order changes the written bytes")
    meta = pq.read_metadata(f1)
    check(meta.num_row_groups == 2, f"{meta.num_row_groups} row groups, expected 2")
    geo = json.loads(meta.metadata[b"geo"])["columns"]["geometry"]
    check(geo["geometry_types"] == ["MultiPolygon", "Polygon"], f"types {geo['geometry_types']}")
    check(geo["bbox"] == [0, -5, 11, 4], f"bbox {geo['bbox']}")
    check("bbox" in geo.get("covering", {}), "no covering bbox")
    out = pq.read_table(f1)
    areas = sorted(shapely.from_wkb(g).area for g in out["geometry"].to_pylist())
    check(areas == [1, 1, 1, 9], f"areas {areas}")
    for r in out.to_pylist():
        g = shapely.from_wkb(r["geometry"])
        b = r["bbox"]
        check(list(g.bounds) == [b["xmin"], b["ymin"], b["xmax"], b["ymax"]], "row bbox")
    check(build_dates.write(table.take([4, 6]), Path(tmp, "3", "x.parquet")) is None,
          "a partition of lines and empty polygons was written")
    check(not Path(tmp, "3", "x.parquet").exists(), "an empty partition left a file")

r = {"acq_dates": [D, D + dt.timedelta(1), D + dt.timedelta(2)],
     "date_shares": [0.0, 1.0, 0.0], "first_date": D, "last_date": D + dt.timedelta(2)}
n = normalize(r)
check(n["acq_dates"] == [D + dt.timedelta(1)] and n["first_date"] == D + dt.timedelta(1)
      and n["last_date"] == D + dt.timedelta(1), f"normalize: {n}")
check(normalize(dict(r, date_shares=[0.0] * 3))["first_date"] is None, "all-zero dates kept")

for e in errors:
    print(f"FAIL: {e}")
print(f"{'FAIL' if errors else 'ok'}: build_dates ({len(errors)} errors)")
raise SystemExit(1 if errors else 0)
