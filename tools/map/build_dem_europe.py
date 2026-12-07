# -*- coding: utf-8 -*-
"""下载并拼接全欧 DEM（Terrarium 瓦片，z7）。

瓦片来源：https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png
解码：高程(米) = R*256 + G + B/256 - 32768

产出（未跟踪的缓存目录）：
  tools/map/source/dem_cache/europe_z7.npy
  tools/map/source/dem_cache/europe_z7.json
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
Z = 7
BOUNDS = dict(west=-32.0, east=72.0, south=16.0, north=77.0)
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def fetch(z, x, y):
    path = os.path.join(CACHE, 'europe_z%d' % z, str(x), '%d.png' % y)
    if os.path.exists(path):
        return path, True
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL % (z, x, y), timeout=25) as r:
                data = r.read()
            with open(path, 'wb') as f:
                f.write(data)
            return path, False
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(0.8)
    return path, False


def main():
    os.makedirs(CACHE, exist_ok=True)
    n = 2 ** Z
    x0, y0 = lonlat_to_tile(BOUNDS['west'], BOUNDS['north'], Z)
    x1, y1 = lonlat_to_tile(BOUNDS['east'], BOUNDS['south'], Z)
    xs, ys = range(x0, x1 + 1), range(y0, y1 + 1)
    jobs = [(Z, x, y) for y in ys for x in xs]
    print('瓦片 %d 个（x %d–%d, y %d–%d）' % (len(jobs), x0, x1, y0, y1), flush=True)

    t0 = time.time()
    done = 0
    missing = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for path, cached in ex.map(lambda j: fetch(*j), jobs):
            done += 1
            if done % 100 == 0:
                print('  %d/%d  %.0fs' % (done, len(jobs), time.time() - t0), flush=True)

    tiles = []
    for y in ys:
        row = []
        for x in xs:
            path = os.path.join(CACHE, 'europe_z%d' % Z, str(x), '%d.png' % y)
            if not os.path.exists(path):
                missing += 1
                row.append(np.zeros((256, 256, 3), dtype=np.uint8))
                continue
            row.append(np.array(Image.open(path).convert('RGB'), dtype=np.uint8))
        tiles.append(np.concatenate(row, axis=1))
    big = np.concatenate(tiles, axis=0)

    r = big[:, :, 0].astype(np.float32)
    g = big[:, :, 1].astype(np.float32)
    b = big[:, :, 2].astype(np.float32)
    elev = r * 256.0 + g + b / 256.0 - 32768.0
    elev[big.sum(axis=2) == 0] = -100.0     # 缺失瓦片当作海

    def tile_edges(x):
        return 180.0 * (2.0 * x / n - 1.0)

    def tile_lat(y):
        return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))

    bounds = dict(
        west=tile_edges(x0), east=tile_edges(x1 + 1),
        north=tile_lat(y0), south=tile_lat(y1 + 1),
        z=Z, tiles=[x0, y0, x1, y1], missing=missing,
    )
    np.save(os.path.join(CACHE, 'europe_z%d.npy' % Z), elev.astype(np.float32))
    with io.open(os.path.join(CACHE, 'europe_z%d.json' % Z), 'w', encoding='utf-8') as f:
        json.dump(bounds, f, ensure_ascii=False, indent=1)

    print('拼接完成 %d×%d，缺 %d 块，范围 %.2f–%.2fE / %.2f–%.2fN，耗时 %.0fs'
          % (elev.shape[1], elev.shape[0], missing,
             bounds['west'], bounds['east'], bounds['south'], bounds['north'],
             time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
