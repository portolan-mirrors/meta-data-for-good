<!-- ops-sync:begin — synced from portolan-sdi/portolan-ops. Edit there, not here. -->
# Portolan agent norms

All agents MUST read this document before starting work, with no exceptions, ever. (Claude Code does not read `AGENTS.md` but imports this file via a one-line `CLAUDE.md`.) Most of this content is synced downstream from `portolan-ops`. Put repo-specific instructions in `AGENTS.md`, never in `CLAUDE.md`, which the sync overwrites.

## Ground rules

Before you start work, read [norms/repos.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md). Also read each norm the task touches: [norms/ci.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/ci.md) for a workflow or CI change, [norms/prose.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/prose.md) for prose you publish, and [norms/docs.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/docs.md) for docs. The [policies](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/) cover contribution, conduct, AI use, and security. Read the policy a task touches. Report a vulnerability as [SECURITY.md](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/SECURITY.md) says.

The [portolan-spec](https://github.com/portolan-sdi/portolan-spec) repo is the absolute ground truth for the Portolan spec. All other tools are downstream of it.

Before documenting any command, flag, or API, verify that it exists.

Use conventional commits always.

All tickets and PRs MUST follow the [templates](https://github.com/portolan-sdi/portolan-ops/blob/main/templates/).

GitHub applies issue forms only in the web UI. With `gh issue create`, write each form field as a `### <field label>` heading, in the form's order. Include each field the selected form requires. When the form has a Priority field, give one of `P0` to `P3` from the [priority rubric](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md#priority). Pass the form's type label with `--label`, and pass the body with `--body-file`.

## Org-wide facts

The canonical homepage is <https://www.portolan-sdi.org/>.

Community discussion happens in the [Portolan Google Group](https://groups.google.com/g/portolan) and the [Portolan channel](https://cloudnativegeo.slack.com/archives/C0A1JBH9529) in Cloud-Native Geo Slack. Planning happens in [org-level GitHub projects](https://github.com/orgs/portolan-sdi/projects/1).

Files between `ops-sync` markers are synced from [portolan-ops](https://github.com/portolan-sdi/portolan-ops). They are overwritten on every sync run. To change one, edit it in portolan-ops.

One canonical home per fact. If a value like a color, URL, or policy line exists in portolan-ops, link to it rather than copying it.
<!-- ops-sync:end -->

## This Repository

The git-backed Portolan catalog of three Data for Good at Meta datasets: the global canopy
height maps v1 and v2, the High Resolution Settlement Layer (HRSL) population COGs, and the
electrical distribution grid maps for six African countries. It publishes to
`s3://portolan-mirrors/meta-data-for-good`, served at
<https://data.source.coop/portolan-mirrors/meta-data-for-good/catalog.json>, and answers
portolan-data [#118](https://github.com/portolan-sdi/portolan-data/issues/118),
[#128](https://github.com/portolan-sdi/portolan-data/issues/128) and
[#58](https://github.com/portolan-sdi/portolan-data/issues/58). Maintainer contact:
nissim@radiant.earth.

### Design

- The canopy height and HRSL rasters stay in Meta's bucket (`s3://dataforgood-fb-data`,
  **us-east-1**, anonymous reads, no CORS), except the CHMv2 COGs. Their `chm` hrefs point
  at Taylor Geospatial Engine Labs' copy, `https://data.source.coop/tge-labs/meta-chm-v2/chm/`
  (CORS, anonymous range reads, same quadkey file names). Its listing is `chm-v2-tge`.
  `build_index.tge_copy` stops the build when a tile is missing there or differs in size, or
  in MD5 where both ETags are plain; `sync.defer_tge_lag` checks the same first and defers
  chm-v2 and chm-v2-10m (kept due, reported as a notice) so other collections still sync. TGE is credited as `processor`, because the spec allows
  one `host` (Portolan Mirrors). Meta's original prefix stays linked (`rel: via`). The CHMv2
  observation-date GeoJSON, CHMv1, CHMv2 10 m and HRSL stay on Meta's bucket, pending the CORS
  ask [facebookresearch/HighResCanopyHeight#20](https://github.com/facebookresearch/HighResCanopyHeight/issues/20). Each tiled collection is a STAC-GeoParquet
  index of the publisher's tiles, Hive-partitioned (at most 19 partitions, so no flat list
  of children), with one STAC item per partition whose `data` asset is the partition file.
- Checksums: hosted files carry sha256. Linked files carry `file:size`, plus MD5 where the
  ETag is single-part (for CHMv2, the ETag in TGE's copy), plus sha256 for the HRSL COGs
  (hashed in full, 1,666 objects). The remaining CHM tiles are multipart; they are not hashed because cross-region reads from
  us-east-1 are billed to the bucket owner and take days.
- CHMv1 and the CHMv1 downsampled tiles are not COGs (stripped, no overviews), despite the
  publisher's readme. They are linked as GeoTIFF, not converted (16.7 TB).
- CHMv2's observation-date GeoJSON (208,602 files, 1.6 TB) is converted to GeoParquet,
  simplified at 3e-5 degrees; the per-tile dates go into the index rows.
- HDX electrical grid: converted in full (GeoParquet, PMTiles, COGs). The CSV points are
  zoom-15 Bing tile centres, not zoom 20 as HDX says.

### Generated files: edit the generator

| File | Generated by |
|---|---|
| `catalog/**` (JSON, README.md, AGENTS.md, styles) | `tools/make_catalog.py`, from `tools/stats/` and `tools/catalog_text.py` |
| `tools/stats/*.json` | the build tools (below), copied by `tools/record_assets.py` |
| `tools/upstream.json` | `tools/sync.py`: the listing digests of the last build |
| `catalog/**/thumbnail.png` | `tools/make_thumbnails.py` (GDAL over the Esri World Light Gray canvas) |
| `catalog/_assets/icon.png` | `tools/icon.py` |
| `docs/cogeo-validation.md` | `tools/validate_cogs.py` |

Every SQL fence and claim check in `catalog/**/*.md` runs in `tests/test_queries.py`.
Quotes in the docs come from the sources named next to them, collected in
`tools/catalog_text.py`.

### Full rebuild

Work in `~/meta-data-for-good/work/` on the root disk. It holds `.venv` with
`tools/requirements.txt`. About 3 h, dominated by the CHMv2 date conversion (CPU-bound).
Run memory-heavy steps under `systemd-run --user --scope -p MemoryMax=40G`.

```bash
W=~/meta-data-for-good/work; PY=$W/.venv/bin/python; T=tools
# Also needed: GDAL command-line tools, tippecanoe, gpio (geoparquet-io 1.8.0), and for the
# gates rashid and stac-node-validator (see .github/workflows/ci.yml).
$PY $T/list_upstream.py $W/listing                     # listings (Meta + chm-v2-tge) + prefixes.json
# CHMv2 observation dates (resumable)
grep /metadata/ $W/listing/chm-v2.tsv | grep '\.geojson' | cut -f1-3 > $W/v2_metadata_listing.tsv
$PY $T/convert_dates.py $W/v2_metadata_listing.tsv $W/v2dates --workers 24
$PY $T/build_dates.py $W/v2dates/parts $W/publish --listing $W/listing/chm-v2.tsv
# HRSL: sha256 of the latest tiles and the VRTs
$PY $T/hrsl_hash_list.py $W $W/hrsl/hash_listing.tsv
$PY $T/hash_objects.py $W/hrsl/hash_listing.tsv $W/hrsl/sha256.tsv
# CHMv1 acquisition dates: the COG the CHMv1 indexes read
curl -fsS -o $W/v1/CHM_acquisition_date.tif --create-dirs \
  https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/forests/v1/alsgedi_global_v6_float/CHM_acquisition_date.tif
mkdir -p $W/publish/canopy-height/chm-v1
gdal_translate -of COG -co COMPRESS=ZSTD -co PREDICTOR=3 -co LEVEL=15 -co BLOCKSIZE=512 \
    -co OVERVIEW_RESAMPLING=NEAREST -co STATISTICS=YES \
    $W/v1/CHM_acquisition_date.tif $W/publish/canopy-height/chm-v1/acquisition-date.tif
# Indexes, footprints, overviews, the HDX grid
$PY $T/build_index.py $W $W/publish                    # every collection
$PY $T/build_tiles.py $W $W/publish
$PY $T/make_overviews.py $W/listing $W/publish chm-v2-10m-mean chm-v2-10m-p95 chm-v1 \
    hrsl_general hrsl_men hrsl_women hrsl_children_under_five hrsl_youth_15_24 \
    hrsl_elderly_60_plus hrsl_women_of_reproductive_age_15_49
$PY $T/build_grid.py $W $W/publish
# State for CI, the measured facts, then the catalog
$PY $T/sync.py $W --record-only            # tools/upstream.json, synced.json, $W/state/_sync/
$PY $T/record_assets.py $W $W/publish
$PY $T/build_grid_index.py $W/publish && $PY $T/record_assets.py $W $W/publish
$PY $T/icon.py
$PY $T/make_catalog.py && $PY $T/make_thumbnails.py $W/publish && $PY $T/make_catalog.py
MDFG_QUERY_LOCAL=1 $PY tests/run_all.py
```

The `--record-only` run writes `tools/upstream.json`, `tools/stats/synced.json` and the
`_sync/` state files (the merged CHMv2 date summaries and the HRSL sha256 table) that CI
needs for a partial rebuild. Upload `$W/state` after the data and the metadata.

### Publishing and the sync

`.github/workflows/sync.yml` probes weekly and rebuilds only changed collections, then
publishes through the org-wide OIDC role
(`arn:aws:iam::939788573396:role/source-coop-portolan-mirrors`, as in
portolan-mirrors/firms-catalog). No repository secret is involved. In CI it rewrites
`write_prefix` to `s3://us-west-2.opendata.source.coop/portolan-mirrors/meta-data-for-good`.

By hand, publish through data.source.coop with `source-coop creds` via the
`source-coop-proxy` profile in `catalog.publish.yaml`, using boto3 from the portolan-cli
tool environment (apt boto3 1.34 fails to sign). Unset `AWS_ACCESS_KEY_ID` and friends
first. Data before metadata; neither script deletes.

```bash
PY=~/.local/share/uv/tools/portolan-cli/bin/python
$PY tools/upload_data.py --confirm && $PY tools/publish.py --confirm && \
  $PY tools/upload_data.py --confirm --data-dir ../work/state
```

### The publish boundary

`catalog/` is the published catalog. Everything in it is published, and nothing outside
it ever is. The data stages in `data_dir` (`../work/publish`), outside the repository.

### The conformance allow-list

`ACCEPTED` in `tests/test_conformance.py` is empty. Never add an entry without a matching
row in `docs/conformance.md`.
