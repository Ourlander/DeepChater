# -*- coding: utf-8 -*-
"""生成 3D 战略地图所需的两张底图：

  map3d_height.png  高度（8 位灰度，0–3000 m）
  map3d_drape.png   贴在起伏上的颜色（直接用现成的 1450 政治图）

投影与 2D 地图一致（LCC + 同一 letterbox），这样两张图逐像素对齐。

用法：python build_map3d_textures.py
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = r'F:\文艺复兴游戏开发'
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
ART = os.path.join(ROOT, 'docs', '大地图', 'art')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')

W, H = 2048, 1536         # 高度网格分辨率
A = 6378137.0
E = math.sqrt(1 - (6356752.314245 / A) ** 2)
LAT1, LAT2, LAT0, LON0 = 35.0, 65.0, 50.0, 15.0
BASE_W, BASE_H = 3200, 2000


def t_fn(phi):
    return np.tan(np.pi / 4 - phi / 2) / np.power(
        (1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2)


def m_fn(phi):
    return np.cos(phi) / np.sqrt(1 - E * E * np.sin(phi) ** 2)


def main():
    elev = np.load(os.path.join(CACHE, 'europe_z7.npy'), mmap_mode='r')
    with io.open(os.path.join(CACHE, 'europe_z7.json'), encoding='utf-8') as f:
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

    cs = [fwd(mb['west'], mb['south']), fwd(mb['east'], mb['north']),
          fwd(mb['west'], mb['north']), fwd(mb['east'], mb['south'])]
    X0 = min(c[0] for c in cs); X1 = max(c[0] for c in cs)
    Y0 = min(c[1] for c in cs); Y1 = max(c[1] for c in cs)
    S = min(BASE_W / (X1 - X0), BASE_H / (Y1 - Y0))
    OX = (BASE_W - (X1 - X0) * S) / 2
    OY = (BASE_H - (Y1 - Y0) * S) / 2

    px = (np.arange(W) + 0.5) / W * BASE_W
    py = (np.arange(H) + 0.5) / H * BASE_H
    XX = (px - OX) / S + X0
    YY = (BASE_H - py - OY) / S + Y0
    XXg, YYg = np.meshgrid(XX, YY)

    rho = np.sqrt(XXg ** 2 + (rho0 - YYg) ** 2)
    th = np.arctan2(XXg, rho0 - YYg)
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
    col = np.clip(((lon - b['west']) / (b['east'] - b['west']) * (gw - 1)), 0, gw - 1)
    mrow = np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    row = np.clip((mn - mrow) / (mn - ms) * (gh - 1), 0, gh - 1)

    z = elev[np.round(row).astype(np.int32), np.round(col).astype(np.int32)].astype(np.float32)
    z = np.where(z < -200, -200, z)
    hgt = np.clip((z + 200) / 3200.0 * 255.0, 0, 255).astype(np.uint8)

    Image.fromarray(hgt, 'L').save(os.path.join(OUT, 'map3d_height.png'))

    # 颜色：直接用现成的 1450 政治图，缩放到同一分辨率
    src = Image.open(os.path.join(ART, 'europe_1450_political.png')).convert('RGB')
    src = src.resize((1600, 1000), Image.LANCZOS)
    src.save(os.path.join(OUT, 'map3d_drape.png'))

    print('高度 %d×%d 与贴图已生成' % (W, H))
    return 0


if __name__ == '__main__':
    sys.exit(main())
