# -*- coding: utf-8 -*-
"""2D 地图的兜底高程：覆盖比 3D 高程更宽的经纬度范围。

3D 用的 heightmap 只有 9.55–12.60 / 42.20–44.60，而 2D 图的 LCC 图幅比这个范围宽
（四角落在范围外），所以图幅两侧会出现没有地形的平涂区。这里按图幅真实范围
再下一份较低分辨率的高程，专门给 2D 用，3D 不受影响。

产出 terrain/heightmap_wide.npy + heightmap_wide_meta.json
"""
import importlib.util
import io
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
TERRAIN = os.path.join(T, 'terrain')
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
ZOOM = 9
TILE = 256


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def unmerc(v):
    return math.degrees(2 * math.atan(math.exp(v)) - math.pi / 2)


def lonlat_to_pixel(lon, lat, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n * TILE
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n * TILE
    return x, y


def fetch_tile(z, x, y):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, '%d_%d_%d.png' % (z, x, y))
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    url = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % (z, x, y)
    r = subprocess.run(['curl.exe', '-sL', '--max-time', '90', '-o', path, url],
                       capture_output=True)
    if r.returncode != 0 or not os.path.exists(path) or os.path.getsize(path) < 100:
        return None
    return path


def decode(path):
    img = Image.open(path).convert('RGB')
    a = np.asarray(img, dtype=np.float32)
    return a[..., 0] * 256.0 + a[..., 1] + a[..., 2] / 256.0 - 32768.0


def main():
    # 从 2D 地图的投影常量反推图幅四角对应的经纬度范围
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)
    C, CX0, CY0, SCALE, OFFX, OFFY = btm._C, btm.CX0, btm.CY0, btm.SCALE, btm.OFFX, btm.OFFY
    W, H = btm.WIDTH, btm.HEIGHT

    lons, lats = [], []
    for px, py in ((0, 0), (W, 0), (0, H), (W, H)):
        x = (px - OFFX) / SCALE + CX0
        y = (H - py - OFFY) / SCALE + CY0
        rho = math.copysign(math.hypot(x, C['rho0'] - y), C['n'])
        theta = math.atan2(x, C['rho0'] - y)
        t = (abs(rho) / (C['a'] * C['F'])) ** (1.0 / C['n'])
        phi = math.pi / 2 - 2 * math.atan(t)
        for _ in range(8):
            e = C['e']
            phi = math.pi / 2 - 2 * math.atan(
                t * ((1 - e * math.sin(phi)) / (1 + e * math.sin(phi))) ** (e / 2))
        lons.append(math.degrees(theta / C['n'] + C['lon0']))
        lats.append(math.degrees(phi))

    west, east = min(lons) - 0.1, max(lons) + 0.1
    south, north = min(lats) - 0.1, max(lats) + 0.1
    print('图幅经纬度范围：%.2f–%.2fE, %.2f–%.2fN' % (west, east, south, north))

    x0, y0 = lonlat_to_pixel(west, north, ZOOM)
    x1, y1 = lonlat_to_pixel(east, south, ZOOM)
    tx0, ty0 = int(x0 // TILE), int(y0 // TILE)
    tx1, ty1 = int(x1 // TILE), int(y1 // TILE)
    print('瓦片范围 %d×%d（z%d）' % (tx1 - tx0 + 1, ty1 - ty0 + 1, ZOOM))

    canvas = np.zeros(((ty1 - ty0 + 1) * TILE, (tx1 - tx0 + 1) * TILE), dtype=np.float32)
    got = 0
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            p = fetch_tile(ZOOM, tx, ty)
            if not p:
                continue
            canvas[(ty - ty0) * TILE:(ty - ty0 + 1) * TILE,
                   (tx - tx0) * TILE:(tx - tx0 + 1) * TILE] = decode(p)
            got += 1
    print('成功瓦片 %d' % got)

    cx0 = int(x0 - tx0 * TILE)
    cy0 = int(y0 - ty0 * TILE)
    cx1 = int(x1 - tx0 * TILE)
    cy1 = int(y1 - ty0 * TILE)
    crop = canvas[cy0:cy1, cx0:cx1]
    hm = np.clip(crop, 0, 65535).astype(np.uint16)
    np.save(os.path.join(TERRAIN, 'heightmap_wide.npy'), hm)
    with io.open(os.path.join(TERRAIN, 'heightmap_wide_meta.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        json.dump(dict(source='Terrarium', zoom=ZOOM,
                       bounds=dict(west=west, south=south, east=east, north=north),
                       width=int(crop.shape[1]), height=int(crop.shape[0]),
                       note='2D 地图兜底高程，范围比 3D 的 heightmap 宽'),
                  f, ensure_ascii=False, indent=1)
    print('已输出 heightmap_wide.npy %dx%d' % (crop.shape[1], crop.shape[0]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
