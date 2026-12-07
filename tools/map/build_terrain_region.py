# -*- coding: utf-8 -*-
"""把任意区域的 DEM 渲染成与一级底图同一投影的 RGBA 地形图。

与 build_terrain_europe.py 相同的映射（复刻审查器 vec.js 的 imageXY），
只是数据源换成更细的局部 DEM；画布仍是 3200×2000，区域外透明。

用法：
  python build_terrain_region.py --dem italy_z9.npy --meta italy_z9.json --out docs/大地图/art/italy_terrain.png
"""
import argparse
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = r'F:\文艺复兴游戏开发'
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')
W, H = 3200, 2000

A = 6378137.0
E = math.sqrt(1 - (6356752.314245 / A) ** 2)
LAT1, LAT2, LAT0, LON0 = 35.0, 65.0, 50.0, 15.0


def t_fn(phi):
    return np.tan(np.pi / 4 - phi / 2) / np.power(
        (1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2)


def m_fn(phi):
    return np.cos(phi) / np.sqrt(1 - E * E * np.sin(phi) ** 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dem', required=True)
    ap.add_argument('--meta', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    elev = np.load(os.path.join(CACHE, args.dem))
    with io.open(os.path.join(CACHE, args.meta), encoding='utf-8') as f:
        b = json.load(f)
    with io.open(META, encoding='utf-8') as f:
        mb = json.load(f)['bounds']

    gh, gw = elev.shape
    mn = math.log(math.tan(math.pi / 4 + math.radians(b['north']) / 2))
    ms = math.log(math.tan(math.pi / 4 + math.radians(b['south']) / 2))

    gy, gx = np.gradient(elev)
    cell_m = 111320.0 * (b['east'] - b['west']) / gw
    slope = np.hypot(gx, gy) / cell_m
    aspect = np.arctan2(-gx, gy)
    az, alt = math.radians(315.0), math.radians(45.0)
    sh_arr = (np.sin(alt) * np.cos(np.arctan(slope)) +
              np.cos(alt) * np.sin(np.arctan(slope)) * np.cos(az - aspect))
    sh_arr = np.clip(sh_arr, 0, 1).astype(np.float32)

    l1, l2 = math.radians(LAT1), math.radians(LAT2)
    l0, lon0 = math.radians(LAT0), math.radians(LON0)
    n = (math.log(m_fn(l1)) - math.log(m_fn(l2))) / (math.log(t_fn(l1)) - math.log(t_fn(l2)))
    F = m_fn(l1) / math.pow(float(t_fn(l1)), n)
    rho0 = A * F * math.pow(float(t_fn(l0)), n)

    def fwd(lon, lat):
        th = n * math.radians(lon - LON0)
        rho = A * F * math.pow(float(t_fn(math.radians(lat))), n)
        return rho * math.sin(th), rho0 - rho * math.cos(th)

    cs = [fwd(mb['west'], mb['south']), fwd(mb['east'], mb['north']),
          fwd(mb['west'], mb['north']), fwd(mb['east'], mb['south'])]
    X0 = min(c[0] for c in cs); X1 = max(c[0] for c in cs)
    Y0 = min(c[1] for c in cs); Y1 = max(c[1] for c in cs)

    S = min(W / (X1 - X0), H / (Y1 - Y0))
    OX = (W - (X1 - X0) * S) / 2
    OY = (H - (Y1 - Y0) * S) / 2
    px = np.arange(W) + 0.5
    py = np.arange(H) + 0.5
    XX = (px - OX) / S + X0
    YY = ((H - py) - OY) / S + Y0
    XX, YY = np.meshgrid(XX, YY)

    rho = np.sqrt(XX ** 2 + (rho0 - YY) ** 2)
    th = np.arctan2(XX, rho0 - YY)
    lon = np.degrees(lon0 + th / n)
    tt = np.power(rho / (A * F), 1.0 / n)
    phi = np.pi / 2 - 2 * np.arctan(tt)
    for _ in range(8):
        phi = np.pi / 2 - 2 * np.arctan(
            tt * np.power((1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2))
    lat = np.degrees(phi)

    col = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
    mrow = np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    row = (mn - mrow) / (mn - ms) * (gh - 1)
    inside = (col >= 0) & (col < gw - 1) & (row >= 0) & (row < gh - 1)

    c0 = np.clip(col.astype(np.int32), 0, gw - 2)
    r0 = np.clip(row.astype(np.int32), 0, gh - 2)
    fx = np.clip(col - c0, 0, 1)
    fy = np.clip(row - r0, 0, 1)

    def bilinear(arr):
        a = arr[r0, c0] * (1 - fx) * (1 - fy) + arr[r0, c0 + 1] * fx * (1 - fy)
        bb = arr[r0 + 1, c0] * (1 - fx) * fy + arr[r0 + 1, c0 + 1] * fx * fy
        return a + bb

    z = bilinear(elev)
    sh = bilinear(sh_arr)

    land = (z > 2) & inside
    r = np.full_like(z, 0.42); g = np.full_like(z, 0.50); bl = np.full_like(z, 0.30)
    t1 = np.clip(z / 600.0, 0, 1)
    r = r * (1 - t1) + 0.55 * t1; g = g * (1 - t1) + 0.46 * t1; bl = bl * (1 - t1) + 0.32 * t1
    t2 = np.clip((z - 600) / 1200.0, 0, 1)
    r = r * (1 - t2) + 0.62 * t2; g = g * (1 - t2) + 0.58 * t2; bl = bl * (1 - t2) + 0.54 * t2
    t3 = np.clip((z - 1800) / 800.0, 0, 1)
    r = r * (1 - t3) + 0.88 * t3; g = g * (1 - t3) + 0.88 * t3; bl = bl * (1 - t3) + 0.90 * t3

    k = 0.55 + 0.75 * sh
    rgb = np.stack([np.clip(r * k, 0, 1), np.clip(g * k, 0, 1), np.clip(bl * k, 0, 1)], axis=2)
    img = (rgb * 255).astype(np.uint8)
    alpha = np.where(land, 255, 0).astype(np.uint8)
    out_path = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    Image.fromarray(np.dstack([img, alpha]), 'RGBA').save(out_path)
    print('已输出 %s  %d×%d' % (args.out, W, H))
    return 0


if __name__ == '__main__':
    sys.exit(main())
