#!/usr/bin/env python3
"""List the publisher's prefixes that this catalog indexes.

Anonymous ListObjectsV2 on `s3://dataforgood-fb-data` (us-east-1), and on Taylor
Geospatial Engine's browser-readable copy of the CHMv2 tiles on Source Cooperative
(`s3://us-west-2.opendata.source.coop/tge-labs/meta-chm-v2/chm/`), which the CHMv2
index links. About 870 list requests in all, a few minutes. Writes one TSV per source,
`key<TAB>size<TAB>etag<TAB>last_modified`, sorted by key, plus the top-level
prefixes under the roots in WATCH, so a new product or version shows up.

    python tools/list_upstream.py OUT_DIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import boto3
from botocore import UNSIGNED
from botocore.config import Config

BUCKET = "dataforgood-fb-data"
SOURCES = {
    "chm-v1": "forests/v1/alsgedi_global_v6_float/",
    "chm-v1-downsampled": "forests/v1/alsgedi_global_v6_float_epsg4326_v3_10deg/",
    "chm-v2": "forests/v2/global/dinov3_global_chm_v2_ml3/",
    "chm-v2-10m-mean": "forests/v2/global/dinov3_global_chm_v2_ml3_10m_mean/",
    "chm-v2-10m-p95": "forests/v2/global/dinov3_global_chm_v2_ml3_10m_p95/",
    "hrsl": "hrsl-cogs/",
    "hrsl-csv": "demographic_csvs/",
}
# Copies elsewhere that the catalog links instead of Meta's bucket: name -> (bucket,
# region, prefix). Taylor Geospatial Engine's CHMv2 copy sends CORS headers; Meta's bucket
# does not.
MIRRORS = {
    "chm-v2-tge": ("us-west-2.opendata.source.coop", "us-west-2", "tge-labs/meta-chm-v2/chm/"),
}
# Where a new version or product would appear.
WATCH = ["", "forests/", "forests/v1/", "forests/v2/", "forests/v2/global/", "hrsl-cogs/",
         "demographic_csvs/"]


def client(region: str = "us-east-1"):
    return boto3.client("s3", region_name=region,
                        config=Config(signature_version=UNSIGNED, retries={"max_attempts": 10}))


def list_keys(s3, prefix: str, bucket: str = BUCKET) -> list[tuple]:
    rows = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
        for o in page.get("Contents", []):
            rows.append((o["Key"], o["Size"], o["ETag"].strip('"'),
                         o["LastModified"].strftime("%Y-%m-%dT%H:%M:%SZ")))
    return sorted(rows)


def list_prefixes(s3, prefix: str) -> list[str]:
    out = []
    for page in s3.get_paginator("list_objects_v2").paginate(
            Bucket=BUCKET, Prefix=prefix, Delimiter="/"):
        out += [p["Prefix"] for p in page.get("CommonPrefixes", [])]
    return sorted(out)


def write(out: Path, name: str, rows: list[tuple]) -> None:
    (out / f"{name}.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in rows))
    print(f"{name}: {len(rows)} objects, {sum(r[1] for r in rows) / 1e12:.3f} TB", flush=True)


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    s3 = client()
    for name, prefix in SOURCES.items():
        write(out, name, list_keys(s3, prefix))
    for name, (bucket, region, prefix) in MIRRORS.items():
        write(out, name, list_keys(client(region), prefix, bucket))
    watch = {p: list_prefixes(s3, p) for p in WATCH}
    (out / "prefixes.json").write_text(json.dumps(watch, indent=1) + "\n")


if __name__ == "__main__":
    main()
