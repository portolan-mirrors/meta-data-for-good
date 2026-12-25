#!/usr/bin/env python3
"""Keep the catalog current with the publisher's bucket and the HDX record.

Each run (weekly in CI, .github/workflows/sync.yml):

1. Lists the prefixes the catalog indexes (tools/list_upstream.py, about 870
   anonymous LIST requests, including Taylor Geospatial Engine's copy of the
   CHMv2 tiles that the CHMv2 index links) and reads the HDX package record.
2. Compares each source's listing with tools/upstream.json, the state of the
   last build: a sha256 of its sorted `key size etag` lines and a count. The
   top-level prefixes are compared too, so a new product or version (for
   example `forests/v3/`) is reported. It is never added automatically.
3. Rebuilds only the collections whose sources changed, in WORK:
   - chm-v2 (when Meta's tiles or TGE's copy change; deferred with
     chm-v2-10m, and reported as a notice, while a Meta tile is missing from
     TGE's copy or differs from it): converts only the
     observation-date GeoJSON files that are new or changed (by ETag),
     rebuilds their date partitions on top of the published ones, then the
     index. chm-v2-10m follows, because its dates come from chm-v2.
   - chm-v1, chm-v1-downsampled: the index (and the acquisition-date COG when
     the publisher's raster changed). The CHMv1 overview is rebuilt only when
     the 1/4000 degree tiles changed.
   - hrsl-*: hashes the new tiles, then the index, footprints and overview.
   - grid-*: the whole HDX conversion (it is small).
4. Regenerates the metadata (tools/make_catalog.py), runs tests/run_all.py,
   and hard-links the rebuilt data files into WORK/changed for the upload.
   The state files in WORK/state/_sync/ are uploaded last, after the
   metadata, so a failed upload keeps the previous state and the next run
   redoes the work.

Prints `changed=<true|false|probe>` for the workflow. `--probe-only` stops
after step 2 and reports what is due. `--force NAME,...` rebuilds named
collections even if unchanged. `--record-only`, after a full build by hand,
writes tools/upstream.json and the _sync/ state files CI needs (the merged
CHMv2 date summaries and the HRSL sha256 table) and rebuilds nothing.

    python tools/sync.py WORK [--probe-only | --record-only] [--force chm-v2,hrsl-general]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
STATE = TOOLS / "upstream.json"
PUBLIC = "https://data.source.coop/portolan-mirrors/meta-data-for-good"
HDX_API = "https://data.humdata.org/api/3/action/package_show?id=electricaldistributiongridmaps"
sys.path.insert(0, str(TOOLS))
from build_index import HRSL_LAYERS, tge_lag  # noqa: E402

HRSL = {cid: layer for layer, (cid, *_r) in HRSL_LAYERS.items()}
# Which listing (or HDX) each collection is built from.
SOURCES = {
    "chm-v1": ["chm-v1"], "chm-v1-downsampled": ["chm-v1-downsampled", "chm-v1"],
    # chm-v2 links TGE's copy of the tiles, so a change there rebuilds the index too.
    "chm-v2": ["chm-v2", "chm-v2-tge"], "chm-v2-10m": ["chm-v2-10m-mean", "chm-v2-10m-p95", "chm-v2"],
    **{cid: [f"hrsl:{layer}", f"hrsl-csv:{HRSL_LAYERS[layer][1]}"] for cid, layer in HRSL.items()},
    "grid": ["hdx"],
}
# The collections and sources held back while TGE's CHMv2 copy lags Meta's bucket.
TGE_DEFERRED = ("chm-v2", "chm-v2-10m")
TGE_SOURCES = ("chm-v2", "chm-v2-tge", "chm-v2-10m-mean", "chm-v2-10m-p95")


def tge_lag_notice(lag: list[str]) -> str:
    """One notice line per lag episode: the same lag gives the same line, so the workflow
    does not repost it weekly, and a different lag gives a new line."""
    tag = hashlib.sha256("\n".join(sorted(lag)).encode()).hexdigest()[:12]
    return (f"TGE's CHMv2 copy (`tge-labs/meta-chm-v2/chm/`) lags Meta's bucket by "
            f"{len(lag)} tiles (lag {tag}): chm-v2 and chm-v2-10m are deferred until it "
            "catches up")


GROUP = {"chm": "canopy-height", "hrsl": "population-density", "grid": "electrical-grid"}


def defer_tge_lag(due: list[str], old: dict, new: dict,
                  work: Path) -> tuple[list[str], list[str]]:
    """Hold back chm-v2 and chm-v2-10m while TGE's copy lags Meta's listing.

    Their sources keep the old digests in the new state, so they stay due and the next
    run tries again; every other due collection still rebuilds. Returns the collections
    still due and the lag (empty when nothing is deferred)."""
    if not set(TGE_DEFERRED) & set(due):
        return due, []
    lag = tge_lag(work)
    if not lag:
        return due, []
    for k in TGE_SOURCES:
        if k in old["sources"]:
            new["sources"][k] = old["sources"][k]
        else:
            new["sources"].pop(k, None)
    return [n for n in due if n not in TGE_DEFERRED], lag


def run(*args: str, **kw) -> None:
    print("+", " ".join(args), flush=True)
    subprocess.run(list(args), check=True, **kw)


def py(script: str, *args: str) -> None:
    run(sys.executable, str(TOOLS / script), *args)


def digest(lines: list[str]) -> dict:
    return {"count": len(lines), "sha256": hashlib.sha256("\n".join(lines).encode()).hexdigest()}


def source_state(listing: Path) -> dict:
    """The digest of each source; an HRSL layer and its CSVs separately."""
    out = {}
    for f in sorted(listing.glob("*.tsv")):
        lines = [" ".join(x.split("\t")[:3]) for x in f.read_text().splitlines()]
        if f.stem == "hrsl":
            for layer in HRSL_LAYERS:
                out[f"hrsl:{layer}"] = digest([x for x in lines
                                                if x.startswith(f"hrsl-cogs/{layer}/")])
        elif f.stem == "hrsl-csv":
            for _layer, (_c, csvtype, _t) in HRSL_LAYERS.items():
                out[f"hrsl-csv:{csvtype}"] = digest(
                    [x for x in lines if x.startswith(f"demographic_csvs/{csvtype}/")])
        else:
            out[f.stem] = digest(lines)
    return out


def hdx_state() -> dict:
    from build_grid import hdx_digest
    with urllib.request.urlopen(HDX_API, timeout=60) as r:
        return hdx_digest(json.load(r)["result"])


def fetch(url: str, dest: Path, required: bool = False, size: int | None = None) -> bool:
    """Download url to dest, with retries. A 404 returns False (a file not published
    yet) unless required; any other failure raises, so a transient error never passes
    for a missing file."""
    import time
    import urllib.error
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            urllib.request.urlretrieve(url, dest)
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and not required:
                print(f"  not published yet: {url}")
                return False
            if attempt == 3 or exc.code == 404:
                raise SystemExit(f"could not fetch {url}: {exc}")
        except OSError as exc:
            if attempt == 3:
                raise SystemExit(f"could not fetch {url}: {exc}")
        time.sleep(5 * (attempt + 1))
    if size is not None and dest.stat().st_size != size:
        raise SystemExit(f"{url}: {dest.stat().st_size} bytes, expected {size}")
    return True


def tsv(path: Path) -> dict[str, tuple[str, str]]:
    out = {}
    for line in path.read_text().splitlines():
        k, size, etag, _lm = line.split("\t")
        out[k] = (size, etag)
    return out


V2_META = "forests/v2/global/dinov3_global_chm_v2_ml3/metadata/"
STATE_DIR = "state"  # WORK/state/_sync/...: uploaded after the data and metadata


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def committed_summary(work: Path, old: dict) -> Path:
    """The CHMv2 date summaries of the last committed build: one row per tile with the
    ETag it was converted at. Each generation is a separate object, named in
    tools/upstream.json, so a run that uploaded state but failed to commit cannot
    move the next run's baseline."""
    ref = old.get("v2_summary")
    if not ref:
        raise SystemExit("tools/upstream.json names no chm-v2 summary: run the full build")
    dest = work / "v2sync" / "base-summary.parquet"
    fetch(f"{PUBLIC}/_sync/{ref['name']}", dest, required=True)
    if sha256_file(dest) != ref["sha256"]:
        raise SystemExit(f"_sync/{ref['name']} does not match tools/upstream.json")
    return dest


def merge_summaries(files: list[Path], dest: Path, drop: set[str] = frozenset()) -> None:
    """One row per tile; a later file wins. Tiles in `drop` are left out."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    rows: dict[str, dict] = {}
    for f in files:
        for r in pq.read_table(f).to_pylist():
            rows[r["tile"]] = r
    for t in drop:
        rows.pop(t, None)
    schema = pq.read_schema(files[0])
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist([rows[k] for k in sorted(rows)], schema=schema), dest,
                   compression="zstd")


def stage_summary(work: Path, summary: Path, new: dict) -> None:
    """Stage a summary generation under a content-addressed name and record it."""
    digest_ = sha256_file(summary)
    name = f"chm-v2-date-summary-{digest_[:16]}.parquet"
    dest = work / STATE_DIR / "_sync" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(summary, dest)
    new["v2_summary"] = {"name": name, "sha256": digest_}


def rebuild_chm_v2(work: Path, data: Path, old: dict, new: dict) -> list[str]:
    """Convert only new or changed date files, drop removed ones, and rebuild the date
    partitions they fall in on top of the published partitions.

    A published partition is used as the base only when its sha256 matches the
    committed stats. Otherwise an earlier run published it and then failed, and
    the partition is rebuilt from all its current tiles."""
    import pyarrow.parquet as pq
    work_v2 = work / "v2sync"
    shutil.rmtree(work_v2, ignore_errors=True)
    base_summary = committed_summary(work, old)
    t = pq.read_table(base_summary, columns=["tile", "etag"]).to_pydict()
    known = dict(zip(t["tile"], t["etag"]))
    lst = tsv(work / "listing" / "chm-v2.tsv")
    current = {k[len(V2_META):-8]: (k, sz, e) for k, (sz, e) in lst.items()
               if k.startswith(V2_META) and k.endswith(".geojson")}
    todo = {tile for tile, v in current.items() if known.get(tile) != v[2]}
    removed = set(known) - set(current)
    committed = json.loads((TOOLS / "stats" / "chm-v2-dates.json").read_text())
    bases: dict[str, Path] = {}
    for p in sorted({tile[:2] for tile in todo | removed}):
        if p not in committed:
            continue  # a new partition: built from its new tiles alone
        if not any(tile[:2] == p for tile in current):
            continue  # every tile gone: the partition ends empty and is retired
        base = work_v2 / "published" / f"qk={p}.parquet"
        url = f"{PUBLIC}/canopy-height/chm-v2/dates/qk={p}/acquisition-dates.parquet"
        if fetch(url, base) and "1220" + sha256_file(base) == committed[p]["file_checksum"]:
            bases[p] = base
        else:
            print(f"chm-v2: published qk={p} is missing or differs from the committed "
                  "stats; rebuilding it from all its tiles")
            todo |= {tile for tile in current if tile[:2] == p}
    touched = sorted(todo | removed)
    print(f"chm-v2: {len(todo)} observation-date files to convert, {len(removed)} removed")
    run_dir = work_v2 / "run"
    if todo:
        job = work_v2 / "todo.tsv"
        job.write_text("".join("\t".join(map(str, current[tile])) + "\n" for tile in sorted(todo)))
        py("convert_dates.py", str(job), str(run_dir), "--workers", "4")
    summary = work_v2 / "summary.parquet"
    if touched:
        (work_v2 / "touched.txt").write_text("\n".join(touched) + "\n")
        for p in sorted({tile[:2] for tile in touched}):
            args = ["--only", p, "--replace", str(work_v2 / "touched.txt"),
                    "--listing", str(work / "listing" / "chm-v2.tsv")]
            if p in bases:
                args += ["--base", str(bases[p])]
            py("build_dates.py", str(run_dir / "parts"), str(data), *args)
        merge_summaries([base_summary, *sorted((run_dir / "parts").glob("summary-*.parquet"))],
                        summary, drop=removed)
    else:
        shutil.copy(base_summary, summary)
    py("build_index.py", str(work), str(data), "chm-v2", f"--v2-summaries={summary}")
    py("build_tiles.py", str(work), str(data), "chm-v2")
    stage_summary(work, summary, new)
    REBUILT["v2_summary"] = summary
    # Upload only what this run rebuilt; other published partitions stay as they are.
    return ["canopy-height/chm-v2/index", "canopy-height/chm-v2/tiles.parquet",
            "canopy-height/chm-v2/tiles.pmtiles",
            *[f"canopy-height/chm-v2/dates/qk={p}" for p in sorted({t[:2] for t in touched})
              if (data / f"canopy-height/chm-v2/dates/qk={p}").exists()]]


REBUILT: dict[str, Path] = {}  # what this invocation rebuilt, for later steps


def rebuild(name: str, work: Path, data: Path, changed_sources: set[str], old: dict,
            new: dict) -> list[str]:
    """Rebuild one collection; return the data paths (relative to data) it rewrote."""
    if name == "chm-v2":
        return rebuild_chm_v2(work, data, old, new)
    if name == "chm-v2-10m":
        # After chm-v2 when both are due, so it reads this run's summaries.
        summary = REBUILT.get("v2_summary") or committed_summary(work, old)
        py("build_index.py", str(work), str(data), "chm-v2-10m", f"--v2-summaries={summary}")
        py("build_tiles.py", str(work), str(data), "chm-v2-10m")
        out = ["canopy-height/chm-v2-10m/index", "canopy-height/chm-v2-10m/tiles.parquet",
               "canopy-height/chm-v2-10m/tiles.pmtiles"]
        if {"chm-v2-10m-mean", "chm-v2-10m-p95"} & changed_sources:
            py("make_overviews.py", str(work / "listing"), str(data), "chm-v2-10m-mean",
               "chm-v2-10m-p95")
            out += ["canopy-height/chm-v2-10m/overview-mean.tif",
                    "canopy-height/chm-v2-10m/overview-p95.tif"]
        return out
    if name in ("chm-v1", "chm-v1-downsampled"):
        cog = data / "canopy-height/chm-v1/acquisition-date.tif"
        out = []
        if name == "chm-v1" or not cog.exists():
            raw = work / "v1" / "CHM_acquisition_date.tif"
            if fetch("https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/"
                     "alsgedi_global_v6_float/CHM_acquisition_date.tif", raw):
                cog.parent.mkdir(parents=True, exist_ok=True)
                run("gdal_translate", "-q", "-of", "COG", "-co", "COMPRESS=ZSTD", "-co",
                    "PREDICTOR=3", "-co", "LEVEL=15", "-co", "BLOCKSIZE=512", "-co",
                    "OVERVIEW_RESAMPLING=NEAREST", "-co", "STATISTICS=YES", str(raw), str(cog))
                out.append("canopy-height/chm-v1/acquisition-date.tif")
        py("build_index.py", str(work), str(data), name)
        py("build_tiles.py", str(work), str(data), name)
        if name == "chm-v1-downsampled" and "chm-v1-downsampled" in changed_sources:
            py("make_overviews.py", str(work / "listing"), str(data), "chm-v1")
            out.append("canopy-height/chm-v1/overview.tif")
        return out + [f"canopy-height/{name}/index", f"canopy-height/{name}/tiles.pmtiles",
                      f"canopy-height/{name}/tiles.parquet"]
    if name in HRSL:
        layer = HRSL[name]
        sha = work / "hrsl" / "sha256.tsv"
        if not sha.exists():
            state = work / "hrsl" / "sha256.parquet"
            fetch(f"{PUBLIC}/_sync/hrsl-sha256.parquet", state, required=True)
            parquet_to_sha(state, sha)
        job = work / "hrsl" / f"todo-{layer}.tsv"
        py("hrsl_hash_list.py", str(work), str(job), layer)
        py("hash_objects.py", str(job), str(sha), "--workers", "8")
        py("build_index.py", str(work), str(data), name)
        py("build_tiles.py", str(work), str(data), name)
        py("make_overviews.py", str(work / "listing"), str(data), layer)
        sha_to_parquet(sha, work / STATE_DIR / "_sync" / "hrsl-sha256.parquet")
        return [f"population-density/{name}"]
    if name == "grid":
        # The HDX files are small: always fetch them afresh.
        shutil.rmtree(work / "hdx" / "raw", ignore_errors=True)
        py("build_grid.py", str(work), str(data))
        return ["electrical-grid"]
    raise SystemExit(f"unknown collection {name}")


def partitions_of(stats: dict, name: str) -> set[str]:
    return set(stats) if name == "chm-v2-dates" else set(stats.get("partitions", {}))


def partition_url(name: str, value: str) -> str:
    if name == "chm-v2-dates":
        return f"{PUBLIC}/canopy-height/chm-v2/dates/qk={value}/acquisition-dates.parquet"
    from build_tiles import PATHS
    key = {"chm-v1-downsampled": "lat_top"}.get(name, "lat_south" if name in HRSL else "qk")
    return f"{PUBLIC}/{PATHS[name]}/index/{key}={value}/items.parquet"


def check_removed(work: Path, accepted: set[str]) -> None:
    """Neither uploader deletes, so a partition that is gone upstream would stay in the
    advertised glob. Compare the rebuilt stats with the committed ones; a vanished
    partition stops the run until a person deletes its object and names it in
    --accept-removed, and the object is then checked to be gone."""
    import urllib.error
    blocked = []
    for f in sorted((TOOLS / "stats").glob("*.json")):
        new_f = work / "stats" / f.name
        if f.stem in ("assets", "upstream_files", "synced", "grid") or not new_f.exists():
            continue
        gone = partitions_of(json.loads(f.read_text()), f.stem) - \
            partitions_of(json.loads(new_f.read_text()), f.stem)
        for v in sorted(gone):
            url = partition_url(f.stem, v)
            if f"{f.stem}:{v}" not in accepted:
                blocked.append(f"{f.stem}:{v} ({url})")
                continue
            try:
                urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60)
                blocked.append(f"{f.stem}:{v} is accepted but still published at {url}")
            except urllib.error.HTTPError as exc:
                if exc.code != 404:
                    raise
    if blocked:
        raise SystemExit("partitions gone upstream; delete each object from the bucket, "
                         "then rerun with --accept-removed:\n  " + "\n  ".join(blocked))


def sha_to_parquet(src: Path, dest: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq
    rows = [line.split("\t") for line in src.read_text().splitlines()]
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table({c: [r[i] for r in rows] for i, c in
                             enumerate(["key", "etag", "size", "sha256"])}), dest)


def parquet_to_sha(src: Path, dest: Path) -> None:
    import pyarrow.parquet as pq
    dest.parent.mkdir(parents=True, exist_ok=True)
    t = pq.read_table(src).to_pydict()
    dest.write_text("".join(f"{k}\t{e}\t{s}\t{h}\n" for k, e, s, h in
                            zip(t["key"], t["etag"], t["size"], t["sha256"])))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--force", default="")
    ap.add_argument("--record-only", action="store_true",
                    help="after a full build by hand: write the state and _sync/ files only")
    ap.add_argument("--accept-removed", default="",
                    help="partitions gone upstream whose bucket objects you deleted, as "
                         "COLLECTION:VALUE,... (for example chm-v2-dates:33)")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    data = work / "publish"
    old = json.loads(STATE.read_text()) if STATE.exists() else {"sources": {}, "prefixes": {}}
    if a.record_only:
        # The state of the snapshot the full build used, not a fresh listing: a change
        # during the build then stays due for the next sync.
        grid = json.loads((work / "hdx" / "grid.json").read_text())
        hdx = grid["hdx"]["state"]
    else:
        py("list_upstream.py", str(work / "listing"))
        hdx = hdx_state()
    new = {"sources": source_state(work / "listing"),
           "prefixes": json.loads((work / "listing" / "prefixes.json").read_text())}
    new["sources"]["hdx"] = hdx
    if "v2_summary" in old:
        new["v2_summary"] = old["v2_summary"]
    changed = {k for k, v in new["sources"].items()
               if {x: v[x] for x in ("count", "sha256")} != {x: old["sources"].get(k, {}).get(x)
                                                           for x in ("count", "sha256")}}
    # A source that shrinks or loses objects is reported, then rebuilt like any change.
    # One line per prefix, so the workflow can tell a reported prefix from a new one.
    notices = []
    for root, kids in new["prefixes"].items():
        for added in sorted(set(kids) - set(old["prefixes"].get(root, kids))):
            notices.append(f"new prefix in s3://dataforgood-fb-data: `{added}`")
    force = {x for x in a.force.split(",") if x}
    due = sorted(n for n, srcs in SOURCES.items() if n in force or set(srcs) & changed)
    if not a.record_only:
        due, lag = defer_tge_lag(due, old, new, work)
        if lag:
            print(f"TGE's copy lags Meta's bucket for {len(lag)} tiles, for example: {lag[0]}")
            notices.append(tge_lag_notice(lag))
    print(f"changed sources: {sorted(changed) or 'none'}")
    print(f"due collections: {due or 'none'}")
    for x in notices:
        print(f"NOTICE {x}")
    (work / "notices.md").write_text("".join(f"- {x}\n" for x in notices))
    out = os.environ.get("GITHUB_OUTPUT")

    def emit(**kw):
        if out:
            with open(out, "a") as f:
                for k, v in kw.items():
                    f.write(f"{k}={v}\n")
        print(" ".join(f"{k}={v}" for k, v in kw.items()))

    if a.record_only:
        # After a full build by hand: the summaries of the full build's active batches.
        import pyarrow as pa
        import pyarrow.parquet as pq
        from v2_batches import active, listing_etags
        etags = listing_etags(work / "listing" / "chm-v2.tsv", V2_META)
        rows = active(work / "v2dates" / "parts", etags)[1]
        if set(rows) != set(etags):
            raise SystemExit(f"{len(set(etags) - set(rows))} date files are not converted")
        summary = work / "v2sync" / "summary.parquet"
        summary.parent.mkdir(parents=True, exist_ok=True)
        schema = pq.read_schema(next((work / "v2dates" / "parts").glob("summary-*.parquet")))
        pq.write_table(pa.Table.from_pylist([rows[k] for k in sorted(rows)], schema=schema),
                       summary, compression="zstd")
        check_removed(work, {x for x in a.accept_removed.split(",") if x})
        shutil.rmtree(work / STATE_DIR, ignore_errors=True)
        stage_summary(work, summary, new)
        sha_to_parquet(work / "hrsl" / "sha256.tsv",
                       work / STATE_DIR / "_sync" / "hrsl-sha256.parquet")
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (TOOLS / "stats").mkdir(exist_ok=True)
        (TOOLS / "stats" / "synced.json").write_text(
            json.dumps({g: now for g in GROUP.values()}, indent=1, sort_keys=True) + "\n")
        STATE.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n")
        emit(changed="false", state_dir=str(work / STATE_DIR))
        return
    if a.probe_only:
        emit(changed="probe" if due else "false", notices="true" if notices else "false")
        return
    if not due:
        emit(changed="false")
        return
    # The builders merge into WORK/stats; start from the committed builder stats so a
    # partial rebuild keeps the facts of everything it did not touch. assets.json,
    # upstream_files.json and synced.json are owned by record_assets.py and this script.
    # Overwrite, so a reused workspace starts from git, not from an older local build.
    (work / "stats").mkdir(parents=True, exist_ok=True)
    for f in (TOOLS / "stats").glob("*.json"):
        if f.stem not in ("assets", "upstream_files", "synced", "grid"):
            shutil.copy(f, work / "stats" / f.name)
    shutil.rmtree(work / STATE_DIR, ignore_errors=True)
    started = time.time() - 1
    # chm-v2-10m reads chm-v2's dates: rebuild it after chm-v2.
    order = sorted(due, key=lambda n: (n == "chm-v2-10m", n))
    rewritten: list[str] = []
    for name in order:
        rewritten += rebuild(name, work, data, changed, old, new)
    check_removed(work, {x for x in a.accept_removed.split(",") if x})
    since = f"--since={started}"
    py("record_assets.py", str(work), str(data), since)
    if "grid" in due:
        # The grid index is built from the generated items, which need the COG facts.
        py("build_grid_index.py", str(data))
        py("record_assets.py", str(work), str(data), since)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    synced_path = TOOLS / "stats" / "synced.json"
    synced = json.loads(synced_path.read_text())
    for name in due:
        synced[GROUP[name.split("-")[0]]] = now
    synced_path.write_text(json.dumps(synced, indent=1, sort_keys=True) + "\n")
    py("make_catalog.py")
    # Thumbnails only for collections whose overview this run rewrote.
    import make_catalog as M
    M.UPSTREAM = M.load("upstream_files")
    M.SYNCED.update(M.load("synced"))
    specs = {**M.colls(), **M.make_grid()}
    thumbs = [cid for cid, c in specs.items()
              if (data / c["overview"]).exists() and (data / c["overview"]).stat().st_mtime >= started]
    if thumbs:
        try:
            py("make_thumbnails.py", str(data), *thumbs)
        except subprocess.CalledProcessError:
            print("thumbnail render failed; keeping the previous images")
        py("make_catalog.py")
    # Only part of the data is staged here, so the metadata gates run light; the
    # rebuilt files were checked by the builders.
    run(sys.executable, str(ROOT / "tests" / "run_all.py"), env={**os.environ, "CI_LIGHT": "1"})
    STATE.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n")
    # The files this run rewrote, hard-linked into one tree for the upload.
    upload = work / "changed"
    shutil.rmtree(upload, ignore_errors=True)
    files: set[Path] = set()
    for rel in rewritten:
        src = data / rel
        files |= {src} if src.is_file() else {f for f in src.rglob("*") if f.is_file()}
    for f in sorted(files):
        dest = upload / f.relative_to(data)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.link(f, dest)
    emit(changed="true", changed_dir=str(upload), state_dir=str(work / STATE_DIR))


if __name__ == "__main__":
    main()
