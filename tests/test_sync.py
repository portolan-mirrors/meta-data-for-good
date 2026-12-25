#!/usr/bin/env python3
"""Unit tests of tools/sync.py's change detection, with no network.

- A listing with one changed ETag changes that source's digest and no other.
- The collections due for a changed source are the ones built from it.
- A change in TGE's CHMv2 copy rebuilds chm-v2 only.
- build_index.tge_copy accepts a matching TGE tile and rejects a missing one, a
  size mismatch, and an MD5 mismatch where both ETags are plain MD5s.
- While TGE's copy lags, defer_tge_lag holds back chm-v2 and chm-v2-10m, keeps their
  old digests so they stay due, and leaves other due collections alone.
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
due = sorted(n for n, srcs in sync.SOURCES.items() if "chm-v2-tge" in srcs)
if due != ["chm-v2"]:
    errors.append(f"a change in TGE's copy should rebuild chm-v2 only, got {due}")

import build_index  # noqa: E402

md5a, md5b = "a" * 32, "b" * 32
tge = {f"{build_index.TGE_V2}0000000000.tif": (10, md5a, "2026"),
       f"{build_index.TGE_V2}0000000001.tif": (10, md5a, "2026")}
if build_index.tge_copy("0000000000", (10, md5a, "2026"), tge) != (10, md5a):
    errors.append("tge_copy rejected a matching tile")
if build_index.tge_copy("0000000000", (10, "c" * 32 + "-3", "2026"), tge) != (10, md5a):
    errors.append("tge_copy rejected a tile whose Meta ETag is multipart")
for label, qk, meta in [("a missing tile", "0000000002", (10, md5a, "2026")),
                        ("a size mismatch", "0000000001", (11, md5a, "2026")),
                        ("an MD5 mismatch", "0000000001", (10, md5b, "2026"))]:
    try:
        build_index.tge_copy(qk, meta, tge)
        errors.append(f"tge_copy accepted {label}")
    except SystemExit:
        pass

V2T = "forests/v2/global/dinov3_global_chm_v2_ml3/chm/"
with tempfile.TemporaryDirectory() as tmp:
    w = Path(tmp)
    (w / "listing").mkdir()
    (w / "listing" / "chm-v2.tsv").write_text(
        f"{V2T}0000000000.tif\t10\t{md5a}\t2026\n{V2T}0000000001.tif\t10\t{md5a}\t2026\n")
    tge_tsv = w / "listing" / "chm-v2-tge.tsv"
    tge_tsv.write_text(f"{build_index.TGE_V2}0000000000.tif\t10\t{md5a}\t2026\n")
    old = {"sources": {"chm-v2": {"count": 1, "sha256": "old"},
                       "chm-v2-tge": {"count": 1, "sha256": "old-tge"}}}
    new = {"sources": {"chm-v2": {"count": 2, "sha256": "new"},
                       "chm-v2-tge": {"count": 1, "sha256": "old-tge"},
                       "hrsl:hrsl_men": {"count": 2, "sha256": "new-men"}}}
    left, lag = sync.defer_tge_lag(["chm-v2", "chm-v2-10m", "hrsl-men"], old, new, w)
    if left != ["hrsl-men"] or len(lag) != 1:
        errors.append(f"a TGE lag should defer chm-v2 and chm-v2-10m only, left {left}")
    if new["sources"]["chm-v2"] != old["sources"]["chm-v2"] or \
            new["sources"]["hrsl:hrsl_men"]["sha256"] != "new-men":
        errors.append("a TGE lag should keep chm-v2's old digest and no other")
    tge_tsv.write_text(tge_tsv.read_text() +
                       f"{build_index.TGE_V2}0000000001.tif\t10\t{md5a}\t2026\n")
    lag_a = sync.tge_lag_notice(["x", "y"])
    if lag_a != sync.tge_lag_notice(["y", "x"]) or lag_a == sync.tge_lag_notice(["x", "z"]):
        errors.append("the TGE lag notice should depend on the lag set only")
    left, lag = sync.defer_tge_lag(["chm-v2", "hrsl-men"], old, new, w)
    if left != ["chm-v2", "hrsl-men"] or lag:
        errors.append(f"a complete TGE copy should defer nothing, left {left}")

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
