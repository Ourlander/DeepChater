# -*- coding: utf-8 -*-
"""区域地形（矩形模式）：只为某个 bbox 生成一张高清地形图，并给出它在一级底图中的位置。

和 build_terrain_region.py 的区别：
  旧版总是输出 3200×2000 全图，等于用全欧分辨率覆盖一个小区，白费像素；
  这里只渲染 bbox 覆盖的那块，像素都花在该区域上，近景才真的清楚。

用法：
  python build_terrain_rect.py --dem lazio_z11.npy --meta lazio_z11.json \
      --out docs/大地图/art/lazio_terrain.png --width 2000 --height 1600 \
      --json docs/大地图/审查器/l1_regions.js --name lazio --km 420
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
BASE_W, BASE_H = 3200, 2000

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
    ap.add_argument('--width', type=int, default=2000)
    ap.add_argument('--height', type=int, default=1600)
    ap.add_argument('--json')
    ap.add_argument('--name', required=True)
    ap.add_argument('--km', type=float, default=420)
    a = ap.parse_args()

    elev = np.load(os.path.join(CACHE, a.dem))
    with io.open(os.path.join(CACHE, a.meta), encoding='utf-8') as f:
        b = json.load(f)
    with io.open(META, encoding='utf-8') as f:
        mb = json.load(f)['bounds']

    l1, l2 = math.radians(LAT1), math.radians(LAT2)
    l0, lon0 = math.radians(LAT0), math.radians(LON0)
    n = (math.log(m_fn(l1)) - math.log(m_fn(l2))) / (math.log(t_fn(l1)) - math.log(t_fn(l2)))
    F = m_fn(l1) / math.pow(float(t_fn(l1)), n)
    rho0 = A * F * math.pow(float(t_fn(l0)), n)

    def fwd(lon, lat):
        th = n * math.radians(lon - LON0)
        rho = A * F * math.pow(float(t_fn(math.radians(lat))), n)
        return rho * math.sin(th), rho0 - rho * math.cos(th)

    # 一级底图的 LCC 范围
    cs = [fwd(mb['west'], mb['south']), fwd(mb['east'], mb['north']),
          fwd(mb['west'], mb['north']), fwd(mb['east'], mb['south'])]
    FX0 = min(c[0] for c in cs)
    FX1 = max(c[0] for c in cs)
    FY0 = min(c[1] for c in cs)
    FY1 = max(c[1] for c in cs)
    S = min(BASE_W / (FX1 - FX0), BASE_H / (FY1 - FY0))
    OX = (BASE_W - (FX1 - FX0) * S) / 2
    OY = (BASE_H - (FY1 - FY0) * S) / 2

    # 区域在 LCC 平面上的矩形
    rc = [fwd(b['west'], b['south']), fwd(b['east'], b['north']),
          fwd(b['west'], b['north']), fwd(b['east'], b['south'])]
    RX0 = min(c[0] for c in rc)
    RX1 = max(c[0] for c in rc)
    RY0 = min(c[1] for c in rc)
    RY1 = max(c[1] for c in rc)

    px = (np.arange(a.width) + 0.5) / a.width * (RX1 - RX0) + RX0
    py = (np.arange(a.height) + 0.5) / a.height * (RY1 - RY0) + RY0
    XX, YY = np.meshgrid(px, py)

    rho = np.sqrt(XX ** 2 + (rho0 - YY) ** 2)
    th = np.arctan2(XX, rho0 - YY)
    lon = np.degrees(lon0 + th / n)
    tt = np.power(rho / (A * F), 1.0 / n)
    phi = np.pi / 2 - 2 * np.arctan(tt)
    for _ in range(8):
        phi = np.pi / 2 - 2 * np.arctan(
            tt * np.power((1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2))
    lat = np.degrees(phi)

    gh, gw = elev.shape
    mn = math.log(math.tan(math.pi / 4 + math.radians(b['north']) / 2))
    ms = math.log(math.tan(math.pi / 4 + math.radians(b['south']) / 2))

    col = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
    mrow = np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    row = (mn - mrow) / (mn - ms) * (gh - 1)
    inside = (col >= 0) & (col < gw - 1) & (row >= 0) & (row < gh - 1)

    c0 = np.clip(col.astype(np.int32), 0, gw - 2)
    r0 = np.clip(row.astype(np.int32), 0, gh - 2)
    fx = np.clip(col - c0, 0, 1)
    fy = np.clip(row - r0, 0, 1)

    def bilinear(arr):
        p = arr[r0, c0] * (1 - fx) * (1 - fy) + arr[r0, c0 + 1] * fx * (1 - fy)
        q = arr[r0 + 1, c0] * (1 - fx) * fy + arr[r0 + 1, c0 + 1] * fx * fy
        return p + q

    z = bilinear(elev)

    # 山体阴影（用 DEM 自身梯度，按实际米数换算）
    cell_m = 111320.0 * (b['east'] - b['west']) / gw
    gy, gx = np.gradient(elev)
    slope = np.hypot(gx, gy) / cell_m
    ks = np.arctan(slope)
    sh_src = np.clip(np.sin(math.radians(45)) * np.cos(ks) +
                     np.cos(math.radians(45)) * np.sin(ks) *
                     np.cos(math.radians(315) - np.arctan2(-gx, gy)), 0, 1)
    sh = bilinear(np.ascontiguousarray(sh_src.astype(np.float32)))

    land = (z > -5) & inside   # 低地（围海造田）在 0–2 m，不能当成海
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
    # 边缘羽化，避免区域图与全欧地形交界出现硬边
    ax = np.minimum(np.arange(a.width) + 0.5, a.width - np.arange(a.width) - 0.5)
    ay = np.minimum(np.arange(a.height) + 0.5, a.height - np.arange(a.height) - 0.5)
    feather = np.minimum(np.minimum(ax[None, :], ay[:, None]) / (0.12 * min(a.width, a.height)), 1.0)
    alpha = (np.where(land, 255, 0) * feather).astype(np.uint8)

    out_path = os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    Image.fromarray(np.dstack([img, alpha]), 'RGBA').save(out_path)

    def to_frac(x, y):
        return [(x - FX0) * S + OX, (FY1 - y) * S + OY]

    f0 = to_frac(RX0, RY1)   # 左上
    f1 = to_frac(RX1, RY0)   # 右下
    rect = [round(f0[0] / BASE_W, 5), round(f0[1] / BASE_H, 5),
            round(f1[0] / BASE_W, 5), round(f1[1] / BASE_H, 5)]

    if a.json:
        jpath = os.path.join(ROOT, a.json)
        old_regions = []
        if os.path.exists(jpath):
            txt = io.open(jpath, encoding='utf-8').read()
            try:
                old_doc = json.loads(txt[txt.index('{'):].rstrip().rstrip(';'))
                old_regions = [r for r in old_doc.get('regions', []) if r.get('name') != a.name]
            except Exception:
                old_regions = []
        doc = dict(note='区域高清地形：坐标为一级底图 0..1 的矩形', regions=old_regions + [
            dict(src='../art/' + os.path.basename(a.out), rect=rect, km=a.km, name=a.name)
        ])
        with io.open(os.path.join(ROOT, a.json), 'w', encoding='utf-8', newline='\n') as f:
            f.write('// 由 tools/map/build_terrain_rect.py 生成，勿手改\nwindow.L1_REGIONS = ')
            json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
            f.write(';\n')

    print('%s：%d×%d，rect=%s，%.0f KB' % (a.out, a.width, a.height, rect,
                                           os.path.getsize(out_path) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
