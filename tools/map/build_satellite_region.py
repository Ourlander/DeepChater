# -*- coding: utf-8 -*-
"""按区域下载卫星图瓦片（Esri World Imagery），供分块地形贴图使用。

用法：
  python build_satellite_region.py --name italy --west 6 --east 18 --south 36 --north 47 --z 11
  python build_satellite_region.py --name lazio --west 10.9 --east 14.3 --south 40.3 --north 43.1 --z 12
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
OUT = os.path.join(ROOT, 'tools', 'map', 'source', 'imagery')
URL = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/%d/%d/%d'


def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def fetch(name, z, x, y):
    path = os.path.join(OUT, '%s_z%d' % (name, z), str(x), '%d.jpg' % y)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request(URL % (z, y, x), headers={'User-Agent': 'Mozilla/5.0'})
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
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True)
    ap.add_argument('--west', type=float, required=True)
    ap.add_argument('--east', type=float, required=True)
    ap.add_argument('--south', type=float, required=True)
    ap.add_argument('--north', type=float, required=True)
    ap.add_argument('--z', type=int, required=True)
    a = ap.parse_args()
    z = a.z

    os.makedirs(OUT, exist_ok=True)
    x0, y0 = lonlat_to_tile(a.west, a.north, z)
    x1, y1 = lonlat_to_tile(a.east, a.south, z)
    xs, ys = range(x0, x1 + 1), range(y0, y1 + 1)
    jobs = [(x, y) for y in ys for x in xs]
    print('%s z%d 瓦片 %d 块' % (a.name, z, len(jobs)), flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: fetch(a.name, z, j[0], j[1]), jobs))

    rows, missing = [], 0
    for y in ys:
        row = []
        for x in xs:
            p = os.path.join(OUT, '%s_z%d' % (a.name, z), str(x), '%d.jpg' % y)
            if not os.path.exists(p) or os.path.getsize(p) < 1000:
                missing += 1
                row.append(np.zeros((256, 256, 3), dtype=np.uint8))
            else:
                row.append(np.asarray(Image.open(p).convert('RGB'), dtype=np.uint8))
        rows.append(np.concatenate(row, axis=1))
    big = np.concatenate(rows, axis=0)
    n = 2 ** z
    meta = dict(west=180.0 * (2.0 * x0 / n - 1.0), east=180.0 * (2.0 * (x1 + 1) / n - 1.0),
                north=math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y0 / n)))),
                south=math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y1 + 1) / n)))),
                z=z, missing=missing)
    np.save(os.path.join(OUT, '%s_z%d.npy' % (a.name, z)), big)
    with io.open(os.path.join(OUT, '%s_z%d.json' % (a.name, z)), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('%s 拼接 %d×%d，缺 %d，%.0fs' % (a.name, big.shape[1], big.shape[0], missing, time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
