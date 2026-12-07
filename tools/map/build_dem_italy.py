# -*- coding: utf-8 -*-
"""下载意大利范围的 z9 DEM 并拼接（比全欧 z7 细 4 倍）。

z9 瓦片尺寸 360/512 ≈ 0.703°，覆盖 6.0–15.0E / 40.0–47.5N 约 13×14 = 182 块。
产出 tools/map/source/dem_cache/italy_z9.npy / .json
"""
import io
import json
import math
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

ROOT = r'F:\文艺复兴游戏开发'
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
Z = 9
BOUNDS = dict(west=6.0, east=15.0, south=40.0, north=47.5)
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def fetch(x, y):
    path = os.path.join(CACHE, 'italy_z%d' % Z, str(x), '%d.png' % y)
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL % (Z, x, y), timeout=25) as r:
                data = r.read()
            with open(path, 'wb') as f:
                f.write(data)
            return path
        except Exception:
            if attempt == 2:
                raise
            time.sleep(0.7)
    return path


def main():
    os.makedirs(CACHE, exist_ok=True)
    x0, y0 = lonlat_to_tile(BOUNDS['west'], BOUNDS['north'], Z)
    x1, y1 = lonlat_to_tile(BOUNDS['east'], BOUNDS['south'], Z)
    xs, ys = range(x0, x1 + 1), range(y0, y1 + 1)
    jobs = [(x, y) for y in ys for x in xs]
    print('z9 瓦片 %d 块' % len(jobs), flush=True)

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: fetch(*j), jobs))

    rows = []
    missing = 0
    for y in ys:
        row = []
        for x in xs:
            p = os.path.join(CACHE, 'italy_z%d' % Z, str(x), '%d.png' % y)
            if not os.path.exists(p) or os.path.getsize(p) < 500:
                missing += 1
                row.append(np.zeros((256, 256, 3), dtype=np.uint8))
                continue
            row.append(np.array(Image.open(p).convert('RGB'), dtype=np.uint8))
        rows.append(np.concatenate(row, axis=1))
    big = np.concatenate(rows, axis=0)

    r = big[:, :, 0].astype(np.float32)
    g = big[:, :, 1].astype(np.float32)
    b = big[:, :, 2].astype(np.float32)
    elev = r * 256.0 + g + b / 256.0 - 32768.0
    elev[big.sum(axis=2) == 0] = -100.0

    n = 2 ** Z

    def tile_edges(x):
        return 180.0 * (2.0 * x / n - 1.0)

    def tile_lat(y):
        return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))

    meta = dict(west=tile_edges(x0), east=tile_edges(x1 + 1),
                north=tile_lat(y0), south=tile_lat(y1 + 1),
                z=Z, missing=missing)
    np.save(os.path.join(CACHE, 'italy_z%d.npy' % Z), elev.astype(np.float32))
    with io.open(os.path.join(CACHE, 'italy_z%d.json' % Z), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('拼接 %d×%d，缺 %d 块，范围 %.2f–%.2fE / %.2f–%.2fN，耗时 %.0fs'
          % (elev.shape[1], elev.shape[0], missing, meta['west'], meta['east'],
             meta['south'], meta['north'], time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
