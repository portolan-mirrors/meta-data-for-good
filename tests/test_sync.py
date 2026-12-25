#!/usr/bin/env python3
"""Unit tests of tools/sync.py's change detection, with no network.

- A listing with one changed ETag changes that source's digest and no other.
- The collections due for a changed source are the ones built from it.
- tools/upstream.json, when present, has a digest for every source sync lists.

Run: python3 tests/test_sync.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import sync  # noqa: E402
except ImportError as exc:  # the build tools need rasterio and pyarrow
    print(f"skip: {exc}")
    raise SystemExit(0)

errors: list[str] = []


def listing(d: Path, etag: str) -> None:
    (d / "chm-v2.tsv").write_text(
        "forests/v2/global/dinov3_global_chm_v2_ml3/chm/0000000000.tif\t10\taaa\t2026\n"
        f"forests/v2/global/dinov3_global_chm_v2_ml3/metadata/0000000000.geojson\t5\t{etag}\t2026\n")
    (d / "hrsl.tsv").write_text(
        "hrsl-cogs/hrsl_men/v1/hrsl_men_lat_0_lon_0.tif\t9\tccc\t2023\n"
        "hrsl-cogs/hrsl_general/v1/hrsl_general_lat_0_lon_0.tif\t9\tddd\t2023\n")


with tempfile.TemporaryDirectory() as tmp:
    a, b = Path(tmp, "a"), Path(tmp, "b")
    a.mkdir()
    b.mkdir()
    listing(a, "bbb")
    listing(b, "changed")
    sa, sb = sync.source_state(a), sync.source_state(b)
    diff = {k for k in sa if sa[k] != sb[k]}
    if diff != {"chm-v2"}:
        errors.append(f"one changed ETag should change only chm-v2, changed {sorted(diff)}")
    if sa["hrsl:hrsl_men"]["count"] != 1 or sa["hrsl:hrsl_general"]["count"] != 1:
        errors.append("HRSL layers are not split into separate sources")

due = sorted(n for n, srcs in sync.SOURCES.items() if "chm-v2" in srcs)
if due != ["chm-v2", "chm-v2-10m"]:
    errors.append(f"a chm-v2 change should rebuild chm-v2 and chm-v2-10m, got {due}")
due = sorted(n for n, srcs in sync.SOURCES.items() if "hrsl:hrsl_men" in srcs)
if due != ["hrsl-men"]:
    errors.append(f"an hrsl_men change should rebuild hrsl-men only, got {due}")

state = ROOT / "tools" / "upstream.json"
if state.exists():
    known = json.loads(state.read_text())["sources"]
    wanted = {s for srcs in sync.SOURCES.values() for s in srcs}
    missing = wanted - set(known)
    if missing:
        errors.append(f"tools/upstream.json has no digest for {sorted(missing)}")

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print("OK: sync change detection")
