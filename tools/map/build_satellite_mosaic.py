# -*- coding: utf-8 -*-
"""下载卫星图（Esri World Imagery）并拼接，供"艺术化地形底图"使用。

z9 ≈ 300 m/像素，比之前的物理地图 z8（600 m）细一倍；
后续再按区域补 z11/z12 做近景。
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
OUT = os.path.join(ROOT, 'tools', 'map', 'source', 'imagery')
Z = 9
BOUNDS = dict(west=-12.0, east=48.0, south=24.0, north=72.0)
URL = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/%d/%d/%d'


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def fetch(x, y):
    path = os.path.join(OUT, 'sat_z%d' % Z, str(x), '%d.jpg' % y)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request(URL % (Z, y, x), headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            with open(path, 'wb') as f:
                f.write(data)
            return path
        except Exception:
            if attempt == 2:
                return None
            time.sleep(0.5)
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    x0, y0 = lonlat_to_tile(BOUNDS['west'], BOUNDS['north'], Z)
    x1, y1 = lonlat_to_tile(BOUNDS['east'], BOUNDS['south'], Z)
    xs, ys = range(x0, x1 + 1), range(y0, y1 + 1)
    jobs = [(x, y) for y in ys for x in xs]
    print('z%d 瓦片 %d 块 (%d×%d)' % (Z, len(jobs), len(xs), len(ys)), flush=True)

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: fetch(*j), jobs))

    rows, missing = [], 0
    for y in ys:
        row = []
        for x in xs:
            p = os.path.join(OUT, 'sat_z%d' % Z, str(x), '%d.jpg' % y)
            if not os.path.exists(p) or os.path.getsize(p) < 1000:
                missing += 1
                row.append(np.zeros((256, 256, 3), dtype=np.uint8))
            else:
                row.append(np.asarray(Image.open(p).convert('RGB'), dtype=np.uint8))
        rows.append(np.concatenate(row, axis=1))
    big = np.concatenate(rows, axis=0)

    n = 2 ** Z
    def tile_lon(x): return 180.0 * (2.0 * x / n - 1.0)
    def tile_lat(y): return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))
    meta = dict(west=tile_lon(x0), east=tile_lon(x1 + 1),
                north=tile_lat(y0), south=tile_lat(y1 + 1), z=Z, missing=missing)

    np.save(os.path.join(OUT, 'sat_z%d.npy' % Z), big)
    with io.open(os.path.join(OUT, 'sat_z%d.json' % Z), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('拼接 %d×%d，缺 %d 块，耗时 %.0fs'
          % (big.shape[1], big.shape[0], missing, time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
