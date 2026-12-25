#!/usr/bin/env python3
"""Validate a sample of the linked GeoTIFFs and every hosted COG with rio-cogeo.

The sample is fixed (seeded), a few files per collection, read remotely
with GDAL (only headers and the first IFDs are fetched). Writes
docs/cogeo-validation.md.

    python tools/validate_cogs.py WORK DATA_DIR
"""
from __future__ import annotations

import os
import random
import sys
from pathlib import Path

from rio_cogeo.cogeo import cog_validate

ROOT = Path(__file__).resolve().parent.parent
UP = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com"
SAMPLE = {"chm-v2": ("chm-v2", "/chm/", 6), "chm-v2-10m-mean": ("chm-v2-10m (mean)", "/chm/", 2),
          "chm-v2-10m-p95": ("chm-v2-10m (p95)", "/chm/", 2), "chm-v1": ("chm-v1", "/chm/", 3),
          "chm-v1-downsampled": ("chm-v1-downsampled", "_p95.tif", 2)}


def keys(work: Path, name: str, needle: str) -> list[str]:
    out = []
    for line in (work / "listing" / f"{name}.tsv").read_text().splitlines():
        k = line.split("\t")[0]
        if needle in k and k.endswith(".tif"):
            out.append(k)
    return out


def main() -> None:
    work, data = Path(sys.argv[1]), Path(sys.argv[2])
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5")
    rng = random.Random(20261224)
    rows = []
    for name, (label, needle, k) in SAMPLE.items():
        for key in rng.sample(keys(work, name, needle), k):
            rows.append((label, f"{UP}/{key}", f"/vsicurl/{UP}/{key}"))
    hrsl = [x for x in keys(work, "hrsl", "/hrsl_general/") if "/v1.5/" in x or "/v1/" in x]
    for key in rng.sample([x for x in hrsl if "/v1.5/" in x], 3) + \
            rng.sample([x for x in hrsl if "/v1/" in x], 2):
        rows.append(("hrsl-general", f"{UP}/{key}", f"/vsicurl/{UP}/{key}"))
    for f in sorted(data.rglob("*.tif")):
        rows.append(("hosted", f.relative_to(data).as_posix(), str(f)))
    lines = ["# COG validation", "",
             "`tools/validate_cogs.py` ran `rio_cogeo.cogeo.cog_validate` (strict=False) on a "
             "fixed random sample of the publisher's GeoTIFFs and on every COG this catalog "
             "hosts.", "", "| Collection | File | Valid COG | Errors | Warnings |",
             "|---|---|---|---|---|"]
    for label, shown, path in rows:
        ok, errors, warnings = cog_validate(path, quiet=True)
        name = shown.rsplit("/", 1)[1] if "://" in shown else shown
        link = f"[{name}]({shown})" if "://" in shown else f"`{name}`"
        lines.append(f"| {label} | {link} | {'yes' if ok else 'no'} | "
                     f"{'; '.join(errors) or '-'} | {'; '.join(warnings) or '-'} |")
        print(label, name, ok, errors, flush=True)
    out = ROOT / "docs" / "cogeo-validation.md"
    out.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
