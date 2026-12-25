#!/usr/bin/env python3
"""Keep the catalog current with the publisher's bucket and the HDX record.

Each run (weekly in CI, .github/workflows/sync.yml):

1. Lists the prefixes the catalog indexes (tools/list_upstream.py, about 650
   anonymous LIST requests) and reads the HDX package record.
2. Compares each source's listing with tools/upstream.json, the state of the
   last build: a sha256 of its sorted `key size etag` lines and a count. The
   top-level prefixes are compared too, so a new product or version (for
   example `forests/v3/`) is reported. It is never added automatically.
3. Rebuilds only the collections whose sources changed, in WORK:
   - chm-v2: converts only the observation-date GeoJSON files that are new or
     changed (by ETag), rebuilds their date partitions on top of the
     published ones, then the index. chm-v2-10m follows, because its dates
     come from chm-v2.
   - chm-v1, chm-v1-downsampled: the index (and the acquisition-date COG when
     the publisher's raster changed). The CHMv1 overview is rebuilt only when
     the 1/4000 degree tiles changed.
   - hrsl-*: hashes the new tiles, then the index, footprints and overview.
   - grid-*: the whole HDX conversion (it is small).
4. Regenerates the metadata (tools/make_catalog.py), runs tests/run_all.py,
   and writes the list of rebuilt data files for the upload step.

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
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
STATE = TOOLS / "upstream.json"
PUBLIC = "https://data.source.coop/portolan-mirrors/meta-data-for-good"
HDX_API = "https://data.humdata.org/api/3/action/package_show?id=electricaldistributiongridmaps"
sys.path.insert(0, str(TOOLS))
from build_index import HRSL_LAYERS  # noqa: E402

HRSL = {cid: layer for layer, (cid, *_r) in HRSL_LAYERS.items()}
# Which listing (or HDX) each collection is built from.
SOURCES = {
    "chm-v1": ["chm-v1"], "chm-v1-downsampled": ["chm-v1-downsampled", "chm-v1"],
    "chm-v2": ["chm-v2"], "chm-v2-10m": ["chm-v2-10m-mean", "chm-v2-10m-p95", "chm-v2"],
    **{cid: [f"hrsl:{layer}", f"hrsl-csv:{HRSL_LAYERS[layer][1]}"] for cid, layer in HRSL.items()},
    "grid": ["hdx"],
}
GROUP = {"chm": "canopy-height", "hrsl": "population-density", "grid": "electrical-grid"}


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
    with urllib.request.urlopen(HDX_API, timeout=60) as r:
        pkg = json.load(r)["result"]
    res = sorted((x["url"], x.get("size"), x.get("last_modified")) for x in pkg["resources"])
    return {"metadata_modified": pkg["metadata_modified"],
            **digest([json.dumps(x) for x in res])}


def fetch(url: str, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(url, dest)
        return True
    except Exception as exc:  # noqa: BLE001 - a missing published file is a fresh start
        print(f"  could not fetch {url}: {exc}")
        return False


def tsv(path: Path) -> dict[str, tuple[str, str]]:
    out = {}
    for line in path.read_text().splitlines():
        k, size, etag, _lm = line.split("\t")
        out[k] = (size, etag)
    return out


def rebuild_chm_v2(work: Path, data: Path) -> None:
    """Convert only new or changed date files, then merge them into the partitions."""
    import pyarrow.parquet as pq
    parts = work / "v2dates" / "parts"
    state = v2_summary_state(work)
    known = {}
    if state.exists():
        t = pq.read_table(state, columns=["tile", "etag"]).to_pydict()
        known = dict(zip(t["tile"], t["etag"]))
    lst = tsv(work / "listing" / "chm-v2.tsv")
    prefix = "forests/v2/global/dinov3_global_chm_v2_ml3/metadata/"
    todo = [(k, s, e) for k, (s, e) in lst.items()
            if k.startswith(prefix) and k.endswith(".geojson")
            and known.get(k[len(prefix):-8]) != e]
    print(f"chm-v2: {len(todo)} observation-date files to convert")
    if todo:
        job = work / "v2dates-todo.tsv"
        job.write_text("".join(f"{k}\t{s}\t{e}\n" for k, s, e in todo))
        py("convert_dates.py", str(job), str(work / "v2dates"), "--workers", "4")
        changed = sorted({k[len(prefix):-8] for k, _s, _e in todo})
        (work / "v2dates-changed.txt").write_text("\n".join(changed) + "\n")
        new_rows = parts.parent / "new"
        new_rows.mkdir(exist_ok=True)
        for f in parts.glob("rows-*.parquet"):
            shutil.move(str(f), new_rows / f.name)
        for p in sorted({t[:2] for t in changed}):
            base = work / "published-dates" / f"qk={p}.parquet"
            args = ["--only", p]
            if fetch(f"{PUBLIC}/canopy-height/chm-v2/dates/qk={p}/acquisition-dates.parquet", base):
                args += ["--base", str(base), "--replace", str(work / "v2dates-changed.txt")]
            py("build_dates.py", str(new_rows), str(data), *args)
    py("build_index.py", str(work), str(data), "chm-v2")
    py("build_tiles.py", str(work), str(data), "chm-v2")
    merged = work / "_sync" / "chm-v2-date-summary.parquet"
    merge_summaries(parts, merged)
    (data / "_sync").mkdir(parents=True, exist_ok=True)
    shutil.copy(merged, data / "_sync" / "chm-v2-date-summary.parquet")


def v2_summary_state(work: Path) -> Path:
    """The per-tile date summaries of the last build, which the chm-v2 and chm-v2-10m
    indexes read. A local full build has them already; CI fetches the merged file."""
    parts = work / "v2dates" / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    state = parts / "summary-0000-state.parquet"
    if not state.exists() and not any(parts.glob("summary-*.parquet")):
        if not fetch(f"{PUBLIC}/_sync/chm-v2-date-summary.parquet", state):
            raise SystemExit("no chm-v2 date summaries: run the full build first")
    return state


def merge_summaries(parts: Path, dest: Path) -> None:
    """One row per tile, the newest conversion winning."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    rows: dict[str, dict] = {}
    for f in sorted(parts.glob("summary-*.parquet")):
        for r in pq.read_table(f).to_pylist():
            rows[r["tile"]] = r
    dest.parent.mkdir(parents=True, exist_ok=True)
    schema = pq.read_schema(next(iter(sorted(parts.glob("summary-*.parquet")))))
    pq.write_table(pa.Table.from_pylist([rows[k] for k in sorted(rows)], schema=schema), dest,
                   compression="zstd")


def rebuild(name: str, work: Path, data: Path, changed_sources: set[str]) -> list[str]:
    """Rebuild one collection; return the data paths (relative to data) it rewrote."""
    if name == "chm-v2":
        rebuild_chm_v2(work, data)
        return ["canopy-height/chm-v2", "_sync"]
    if name == "chm-v2-10m":
        v2_summary_state(work)
        py("build_index.py", str(work), str(data), "chm-v2-10m")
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
            fetch(f"{PUBLIC}/_sync/hrsl-sha256.parquet", work / "_sync" / "hrsl-sha256.parquet")
            parquet_to_sha(work / "_sync" / "hrsl-sha256.parquet", sha)
        vrt = work / "listing" / "vrt" / f"{layer}-latest.vrt"
        fetch(f"https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/hrsl-cogs/{layer}/"
              f"{layer}-latest.vrt", vrt)
        import re
        lst = tsv(work / "listing" / "hrsl.tsv")
        job = work / "hrsl" / f"todo-{layer}.tsv"
        keys = [f"hrsl-cogs/{layer}/{s}" for s in re.findall(
            r'<SourceFilename relativeToVRT="1">([^<]+)</SourceFilename>', vrt.read_text())]
        keys.append(f"hrsl-cogs/{layer}/{layer}-latest.vrt")
        job.write_text("".join(f"{k}\t{lst[k][0]}\t{lst[k][1]}\n" for k in keys))
        py("hash_objects.py", str(job), str(sha), "--workers", "8")
        py("build_index.py", str(work), str(data), name)
        py("build_tiles.py", str(work), str(data), name)
        py("make_overviews.py", str(work / "listing"), str(data), layer)
        sha_to_parquet(sha, data / "_sync" / "hrsl-sha256.parquet")
        return [f"population-density/{name}", "_sync/hrsl-sha256.parquet"]
    if name == "grid":
        py("build_grid.py", str(work), str(data))
        return ["electrical-grid"]
    raise SystemExit(f"unknown collection {name}")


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
    if not src.exists():
        dest.touch()
        return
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
    a = ap.parse_args()
    work = Path(a.work).resolve()
    data = work / "publish"
    old = json.loads(STATE.read_text()) if STATE.exists() else {"sources": {}, "prefixes": {}}
    py("list_upstream.py", str(work / "listing"))
    new = {"sources": source_state(work / "listing"),
           "prefixes": json.loads((work / "listing" / "prefixes.json").read_text())}
    new["sources"]["hdx"] = hdx_state()
    changed = {k for k, v in new["sources"].items()
               if {x: v[x] for x in ("count", "sha256")} != {x: old["sources"].get(k, {}).get(x)
                                                           for x in ("count", "sha256")}}
    # A source that shrinks or loses objects is reported, then rebuilt like any change.
    notices = []
    for root, kids in new["prefixes"].items():
        added = sorted(set(kids) - set(old["prefixes"].get(root, kids)))
        if added:
            notices.append(f"new prefixes under `{root or '/'}`: " + ", ".join(added))
    force = {x for x in a.force.split(",") if x}
    due = sorted(n for n, srcs in SOURCES.items() if n in force or set(srcs) & changed)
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
        merge_summaries(work / "v2dates" / "parts", data / "_sync" / "chm-v2-date-summary.parquet")
        sha_to_parquet(work / "hrsl" / "sha256.tsv", data / "_sync" / "hrsl-sha256.parquet")
        STATE.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n")
        emit(changed="false")
        return
    if a.probe_only:
        emit(changed="probe" if due else "false", notices="true" if notices else "false")
        return
    if not due:
        emit(changed="false")
        return
    # The builders merge into WORK/stats; start from the committed stats so a partial
    # rebuild keeps the facts of everything it did not touch.
    (work / "stats").mkdir(parents=True, exist_ok=True)
    for f in (TOOLS / "stats").glob("*.json"):
        if not (work / "stats" / f.name).exists():
            shutil.copy(f, work / "stats" / f.name)
    # chm-v2-10m reads chm-v2's dates: rebuild it after chm-v2.
    order = sorted(due, key=lambda n: (n == "chm-v2-10m", n))
    rewritten: list[str] = []
    for name in order:
        rewritten += rebuild(name, work, data, changed)
    py("record_assets.py", str(work), str(data))
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    synced_path = TOOLS / "stats" / "synced.json"
    synced = json.loads(synced_path.read_text())
    for name in due:
        synced[GROUP[name.split("-")[0]]] = now
    synced_path.write_text(json.dumps(synced, indent=1, sort_keys=True) + "\n")
    thumbs = [n for n in due if n not in ("grid", "chm-v2")] + \
             (["grid-cells", "grid-rasters"] if "grid" in due else []) + \
             (["chm-v2"] if "chm-v2" in due else [])
    py("make_catalog.py")
    try:
        py("make_thumbnails.py", str(data), *thumbs)
    except subprocess.CalledProcessError:
        print("thumbnail render failed; keeping the previous images")
    py("make_catalog.py")
    run(sys.executable, str(ROOT / "tests" / "run_all.py"))
    STATE.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n")
    # The files this run rewrote, hard-linked into one tree for the upload.
    upload = work / "changed"
    shutil.rmtree(upload, ignore_errors=True)
    for rel in rewritten:
        src = data / rel
        files = [src] if src.is_file() else [f for f in src.rglob("*") if f.is_file()]
        for f in files:
            dest = upload / f.relative_to(data)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(f, dest)
    emit(changed="true", changed_dir=str(upload))


if __name__ == "__main__":
    main()
