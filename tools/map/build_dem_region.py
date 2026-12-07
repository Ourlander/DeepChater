# -*- coding: utf-8 -*-
"""下载任意区域的 z9 DEM 并拼接（Terrarium）。

用法：
  python build_dem_region.py --name centraleurope --west 2 --east 20 --south 42 --north 55

产出 tools/map/source/dem_cache/<name>_z9.npy / .json
"""
import argparse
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
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def fetch(name, z, x, y):
    path = os.path.join(CACHE, '%s_z%d' % (name, z), str(x), '%d.png' % y)
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL % (z, x, y), timeout=25) as r:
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
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True)
    ap.add_argument('--west', type=float, required=True)
    ap.add_argument('--east', type=float, required=True)
    ap.add_argument('--south', type=float, required=True)
    ap.add_argument('--north', type=float, required=True)
    ap.add_argument('--z', type=int, default=9)
    a = ap.parse_args()
    Z = a.z

    os.makedirs(CACHE, exist_ok=True)
    x0, y0 = lonlat_to_tile(a.west, a.north, Z)
    x1, y1 = lonlat_to_tile(a.east, a.south, Z)
    xs, ys = range(x0, x1 + 1), range(y0, y1 + 1)
    jobs = [(x, y) for y in ys for x in xs]
    print('%s：z%d 瓦片 %d 块' % (a.name, Z, len(jobs)), flush=True)

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: fetch(a.name, Z, *j), jobs))

    rows = []
    missing = 0
    for y in ys:
        row = []
        for x in xs:
            p = os.path.join(CACHE, '%s_z%d' % (a.name, Z), str(x), '%d.png' % y)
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

    def tile_lon(x):
        return 180.0 * (2.0 * x / n - 1.0)

    def tile_lat(y):
        return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))

    meta = dict(west=tile_lon(x0), east=tile_lon(x1 + 1),
                north=tile_lat(y0), south=tile_lat(y1 + 1),
                z=Z, missing=missing)
    np.save(os.path.join(CACHE, '%s_z%d.npy' % (a.name, Z)), elev.astype(np.float32))
    with io.open(os.path.join(CACHE, '%s_z%d.json' % (a.name, Z)), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('拼接 %d×%d，缺 %d 块，范围 %.2f–%.2fE / %.2f–%.2fN，耗时 %.0fs'
          % (elev.shape[1], elev.shape[0], missing, meta['west'], meta['east'],
             meta['south'], meta['north'], time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
