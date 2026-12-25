#!/usr/bin/env python3
"""Render each collection's framed 3:2 PNG thumbnail from its overview COG.

The frame is 1024 x 683 px in Web Mercator over the Esri World Light Gray
canvas, centred on the collection's THUMB point (make_catalog.colls()) so
sibling cards differ. The overview is RGBA; where its alpha is 0 the basemap
shows. A render with less than a tenth of the frame coloured fails and keeps
the previous image.

    python tools/make_thumbnails.py DATA_DIR [collection ...]
"""
from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_catalog as M  # noqa: E402

W, H = 1024, 683
R = 6378137.0
BASEMAP = """<GDAL_WMS><Service name="TMS"><ServerUrl>https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/${z}/${y}/${x}</ServerUrl></Service>
<DataWindow><UpperLeftX>-20037508.34</UpperLeftX><UpperLeftY>20037508.34</UpperLeftY><LowerRightX>20037508.34</LowerRightX><LowerRightY>-20037508.34</LowerRightY><TileLevel>15</TileLevel><TileCountX>1</TileCountX><TileCountY>1</TileCountY><YOrigin>top</YOrigin></DataWindow>
<Projection>EPSG:3857</Projection><BlockSizeX>256</BlockSizeX><BlockSizeY>256</BlockSizeY><BandsCount>3</BandsCount></GDAL_WMS>"""
MIN_COVER = 0.1


def bounds(lon: float, lat: float, width: float) -> list[float]:
    cx = R * math.radians(lon)
    cy = R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    half_w = R * math.radians(width) / 2
    return [cx - half_w, cy - half_w * H / W, cx + half_w, cy + half_w * H / W]


def warp(path: str, b: list[float], alg: str, tmp: Path) -> np.ndarray:
    out = tmp / f"{Path(path).stem}-frame.tif"
    subprocess.run(["gdalwarp", "-q", "-overwrite", "-t_srs", "EPSG:3857", "-te", *map(str, b),
                    "-ts", str(W), str(H), "-r", alg, "-dstnodata", "0", path, str(out)],
                   check=True)
    with rasterio.open(out) as ds:
        return ds.read()


def render(data: Path, cid: str, c: dict) -> None:
    if not (data / c["overview"]).exists():
        print(f"{cid}: overview not staged in this run; keeping the thumbnail")
        return
    lon, lat, width = c["thumb"]
    b = bounds(lon, lat, width)
    dest = M.CATALOG / c["group"] / cid / "thumbnail.png"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        (tmp / "basemap.xml").write_text(BASEMAP)
        base = warp(str(tmp / "basemap.xml"), b, "bilinear", tmp).transpose(1, 2, 0)
        rgba = warp(str(data / c["overview"]), b, "near", tmp).transpose(1, 2, 0)
    base, rgba = base.astype(np.float32), rgba.astype(np.float32)
    alpha = rgba[..., 3:4] / 255
    img = base * (1 - alpha) + rgba[..., :3] * alpha
    cover = float((alpha[..., 0] > 0).mean())
    if cover < MIN_COVER:
        raise SystemExit(f"{cid}: only {cover:.0%} of the frame is coloured; keeping the "
                         "previous thumbnail")
    dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img.astype(np.uint8)).save(dest, optimize=True)
    print(f"{cid}: {cover:.0%} coloured")


def main() -> None:
    data = Path(sys.argv[1])
    M.UPSTREAM = M.load("upstream_files")
    M.SYNCED.update(M.load("synced"))
    cs = M.colls()
    cs.update(M.make_grid())
    for cid in sys.argv[2:] or list(cs):
        render(data, cid, cs[cid])


if __name__ == "__main__":
    main()
