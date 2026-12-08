# -*- coding: utf-8 -*-
"""把 Esri 物理地形图（墨卡托拼接）重投影到一级底图的 LCC 画布。

产物：docs/大地图/审查器/codex-map3d/physical_lcc.jpg（8192×5120）
坐标与政治图集/地形网格一致，可直接当 3D 地形的底色贴图。
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = r'F:\文艺复兴游戏开发'
SRC = os.path.join(ROOT, 'tools', 'map', 'source', 'imagery')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'codex-map3d', 'physical_lcc.jpg')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')

W, H = 8192, 5120
A = 6378137.0
E = math.sqrt(1 - (6356752.314245 / A) ** 2)
LAT1, LAT2, LAT0, LON0 = 35.0, 65.0, 50.0, 15.0


def t_fn(phi):
    return np.tan(np.pi / 4 - phi / 2) / np.power(
        (1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2)


def m_fn(phi):
    return np.cos(phi) / np.sqrt(1 - E * E * np.sin(phi) ** 2)


def main():
    big = np.load(os.path.join(SRC, 'physical_z8.npy'), mmap_mode='r')
    with io.open(os.path.join(SRC, 'physical_z8.json'), encoding='utf-8') as f:
        b = json.load(f)
    with io.open(META, encoding='utf-8') as f:
        mb = json.load(f)['bounds']

    gh, gw = big.shape[0], big.shape[1]
    mn = math.log(math.tan(math.pi / 4 + math.radians(b['north']) / 2))
    ms = math.log(math.tan(math.pi / 4 + math.radians(b['south']) / 2))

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

    out = np.zeros((H, W, 3), dtype=np.uint8)
    px = (np.arange(W) + 0.5)
    strip = 128
    for y0 in range(0, H, strip):
        y1 = min(H, y0 + strip)
        py = (np.arange(y0, y1) + 0.5)
        XX = (px - OX) / S + X0
        YY = (H - py - OY) / S + Y0
        XXg, YYg = np.meshgrid(XX, YY)

        rho = np.sqrt(XXg ** 2 + (rho0 - YYg) ** 2)
        th = np.arctan2(XXg, rho0 - YYg)
        lon = np.degrees(lon0 + th / n)
        tt = np.power(rho / (A * F), 1.0 / n)
        phi = np.pi / 2 - 2 * np.arctan(tt)
        for _ in range(6):
            phi = np.pi / 2 - 2 * np.arctan(
                tt * np.power((1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2))
        lat = np.degrees(phi)

        col = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
        mrow = np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
        row = (mn - mrow) / (mn - ms) * (gh - 1)
        inside = (col >= 0) & (col < gw - 1) & (row >= 0) & (row < gh - 1)

        c0 = np.clip(col.astype(np.int32), 0, gw - 2)
        r0 = np.clip(row.astype(np.int32), 0, gh - 2)
        fx = np.clip(col - c0, 0, 1)[..., None]
        fy = np.clip(row - r0, 0, 1)[..., None]
        a = big[r0, c0].astype(np.float32)
        bb = big[r0, c0 + 1].astype(np.float32)
        c = big[r0 + 1, c0].astype(np.float32)
        d = big[r0 + 1, c0 + 1].astype(np.float32)
        val = (a * (1 - fx) + bb * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
        val[~inside] = (120, 140, 150)
        out[y0:y1] = np.clip(val, 0, 255).astype(np.uint8)
        print('行 %d/%d' % (y1, H), flush=True)

    im = Image.fromarray(out).resize((6144, 3840), Image.LANCZOS)
    im.save(OUT, quality=86, optimize=True)
    print('已输出 %s  %d×%d  %.1f MB' % (OUT, im.width, im.height,
                                          os.path.getsize(OUT) / 1024 / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
