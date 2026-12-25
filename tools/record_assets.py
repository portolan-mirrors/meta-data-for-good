#!/usr/bin/env python3
"""Record the facts make_catalog.py needs about files it cannot see in CI.

- tools/stats/assets.json: size, sha256 and, for a GeoTIFF, CRS, shape and
  transform of every hosted collection-level file in the staging tree
  (data_dir), except the index and date partitions, which build_index.py and
  build_dates.py record.
- tools/stats/upstream_files.json: size and checksum of each publisher file a
  collection links as an asset, from the copy the build downloaded
  (WORK/upstream, WORK/v1) or, failing that, from a single-part ETag.
- copies WORK/stats/*.json and WORK/hdx/grid.json into tools/stats/.

    python tools/record_assets.py WORK DATA_DIR [--since=EPOCH]
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import rasterio

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "stats"
UP = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    args = sys.argv[1:]
    # --since=EPOCH: record only files written at or after it (a sync run's start), so
    # a reused workspace's older files never overwrite the committed facts.
    since = 0.0
    for x in [x for x in args if x.startswith("--since=")]:
        since = float(x.split("=", 1)[1])
        args.remove(x)
    work, data = Path(args[0]), Path(args[1])

    def fresh(f: Path) -> bool:
        return f.stat().st_mtime >= since

    OUT.mkdir(parents=True, exist_ok=True)
    # Merge: a sync run stages only the files it rebuilt.
    old = OUT / "assets.json"
    assets = json.loads(old.read_text()) if old.exists() else {}
    for f in sorted(data.rglob("*")):
        rel = f.relative_to(data).as_posix()
        if not f.is_file() or "/index/" in rel or "/dates/" in rel or not fresh(f):
            continue
        a = {"size": f.stat().st_size, "sha256": sha256(f)}
        if f.suffix == ".tif":
            with rasterio.open(f) as r:
                a.update(crs=r.crs.to_string(), shape=[r.height, r.width],
                         transform=[round(x, 12) for x in list(r.transform)[:6]])
        assets[rel] = a
    (OUT / "assets.json").write_text(json.dumps(assets, indent=1, sort_keys=True) + "\n")
    old = OUT / "upstream_files.json"
    upstream = json.loads(old.read_text()) if old.exists() else {}
    local = {"forests/v1/alsgedi_global_v6_float/CHM_acquisition_date.tif":
             work / "v1" / "CHM_acquisition_date.tif"}
    for f in sorted((work / "upstream").rglob("*")):
        if f.is_file() and not f.name.endswith(".etag") and f.suffix != ".yaml":
            local[f.relative_to(work / "upstream").as_posix()] = f
    for key, f in sorted((k, f) for k, f in local.items() if f.exists() and fresh(f)):
        upstream[f"{UP}/{key}"] = {"file:size": f.stat().st_size,
                                   "file:checksum": "1220" + sha256(f)}
    listing = {}
    for t in (work / "listing").glob("*.tsv"):
        for line in t.read_text().splitlines():
            k, size, etag, _ = line.split("\t")
            listing[k] = (int(size), etag)
    # Facts from the listing, refreshed on every run (md5 multihash: d5 01 10).
    for key in ["forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/README.md"]:
        if key in listing:
            size, etag = listing[key]
            upstream[f"{UP}/{key}"] = {"file:size": size, **(
                {"file:checksum": "d50110" + etag} if "-" not in etag else {})}
    (OUT / "upstream_files.json").write_text(json.dumps(upstream, indent=1, sort_keys=True) + "\n")
    for f in (work / "stats").glob("*.json"):
        if fresh(f):
            shutil.copy(f, OUT / f.name)
    if (work / "hdx" / "grid.json").exists() and fresh(work / "hdx" / "grid.json"):
        shutil.copy(work / "hdx" / "grid.json", OUT / "grid.json")
    print(f"{len(assets)} hosted files, {len(upstream)} upstream files")


if __name__ == "__main__":
    main()
