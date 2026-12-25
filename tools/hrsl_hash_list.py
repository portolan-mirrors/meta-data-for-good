#!/usr/bin/env python3
"""Write the hash job for HRSL layers: the tiles each layer's -latest.vrt lists,
and the VRT itself, as `key size etag` lines for tools/hash_objects.py.

Reads WORK/listing/hrsl.tsv (tools/list_upstream.py) and downloads each VRT
to WORK/upstream/hrsl-cogs/<layer>/ (checked against the listed size).

    python tools/hrsl_hash_list.py WORK OUT [layer ...]
"""
from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_index import HRSL_LAYERS, HTTPS  # noqa: E402


def main() -> None:
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    layers = sys.argv[3:] or list(HRSL_LAYERS)
    lst = {}
    for line in (work / "listing" / "hrsl.tsv").read_text().splitlines():
        k, size, etag, _lm = line.split("\t")
        lst[k] = (size, etag)
    lines = []
    for layer in layers:
        vkey = f"hrsl-cogs/{layer}/{layer}-latest.vrt"
        vrt = work / "upstream" / vkey
        vrt.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{HTTPS}/{vkey}", vrt)
        if str(vrt.stat().st_size) != lst[vkey][0]:
            raise SystemExit(f"{vkey}: downloaded {vrt.stat().st_size} bytes, listed {lst[vkey][0]}")
        (vrt.parent / (vrt.name + ".etag")).write_text(lst[vkey][1])
        srcs = re.findall(r'<SourceFilename relativeToVRT="1">([^<]+)</SourceFilename>',
                          vrt.read_text())
        for key in [f"hrsl-cogs/{layer}/{src}" for src in srcs] + [vkey]:
            if key not in lst:
                raise SystemExit(f"{vkey} lists {key}, which is not in the bucket")
            lines.append(f"{key}\t{lst[key][0]}\t{lst[key][1]}\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(lines))
    print(f"{len(lines)} objects")


if __name__ == "__main__":
    main()
