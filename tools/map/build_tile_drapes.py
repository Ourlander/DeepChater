# -*- coding: utf-8 -*-
"""按地形块生成各自的贴图（修复"一张全欧贴图套所有块"的问题）。

每块：
  europe_z7   rect [0,0,1,1]              → 8192×5120
  italy_z9    rect [0.36588,0.57767,...]  → 2048×2151
  lazio_z11   rect [...]                  → 1536×1679
  flanders_z11 rect [...]                 → 1536×1615

每块的贴图严格覆盖自己的 rect，几何体用自带 0..1 UV，不再需要全画布 UV。
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = r'F:\文艺复兴游戏开发'
IMG = os.path.join(ROOT, 'tools', 'map', 'source', 'imagery')
DEM = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'codex-map3d')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')

BASE_W, BASE_H = 3200, 2000
A = 6378137.0
E = math.sqrt(1 - (6356752.314245 / A) ** 2)
LAT1, LAT2, LAT0, LON0 = 35.0, 65.0, 50.0, 15.0

TILES = [
    ('europe', [0.0, 0.0, 1.0, 1.0], 'sat_z9', 'europe_z7', 8192),
    ('italy', [0.36588, 0.57767, 0.46795, 0.74918], 'italy_z11', 'italy_z9', 2048),
    ('lazio', [0.42076, 0.67944, 0.45559, 0.74041], 'lazio_z12', 'lazio_z11', 1536),
    ('flanders', [0.35323, 0.46190, 0.40018, 0.54083], 'flanders_z12', 'flanders_z11', 1536),
    ('france', [0.3168, 0.4906, 0.3887, 0.6220], 'france_z11', 'europe_z7', 4096),
]


def t_fn(phi):
    return np.tan(np.pi / 4 - phi / 2) / np.power(
        (1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2)


def m_fn(phi):
    return np.cos(phi) / np.sqrt(1 - E * E * np.sin(phi) ** 2)


def main():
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

    for name, rect, sat, dem, wpx in TILES:
        spath = os.path.join(IMG, sat + '.npy')
        smeta = os.path.join(IMG, sat + '.json')
        if not (os.path.exists(spath) and os.path.exists(smeta)):
            print('跳过（缺卫星数据）', name, sat)
            continue
        big = np.load(spath, mmap_mode='r')
        with io.open(smeta, encoding='utf-8') as f:
            sb = json.load(f)
        gh, gw = big.shape[0], big.shape[1]
        mn = math.log(math.tan(math.pi / 4 + math.radians(sb['north']) / 2))
        ms = math.log(math.tan(math.pi / 4 + math.radians(sb['south']) / 2))

        u0, v0, u1, v1 = rect
        hpx = max(16, int(round(wpx * (v1 - v0) * BASE_H / ((u1 - u0) * BASE_W))))
        arr = np.zeros((hpx, wpx, 3), dtype=np.uint8)

        pxw = np.arange(wpx) + 0.5
        strip = 64
        for y0 in range(0, hpx, strip):
            y1 = min(hpx, y0 + strip)
            pyw = np.arange(y0, y1) + 0.5
            u = (u0 + pxw / wpx * (u1 - u0))[None, :]
            v = (v0 + pyw / hpx * (v1 - v0))[:, None]
            XX = (u * BASE_W - OX) / S + X0
            YY = (BASE_H - v * BASE_H - OY) / S + Y0
            XXg = np.broadcast_to(XX, (len(pyw), wpx))
            YYg = np.broadcast_to(YY, (len(pyw), wpx))

            rho = np.sqrt(XXg ** 2 + (rho0 - YYg) ** 2)
            th = np.arctan2(XXg, rho0 - YYg)
            lon = np.degrees(lon0 + th / n)
            tt = np.power(rho / (A * F), 1.0 / n)
            phi = np.pi / 2 - 2 * np.arctan(tt)
            for _ in range(5):
                phi = np.pi / 2 - 2 * np.arctan(
                    tt * np.power((1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2))
            lat = np.degrees(phi)

            col = (lon - sb['west']) / (sb['east'] - sb['west']) * (gw - 1)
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
            val[~inside] = (70, 104, 120)
            arr[y0:y1] = np.clip(val, 0, 255).astype(np.uint8)

        im = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(1.1))
        a2 = np.asarray(im, dtype=np.float32) / 255.0
        gray = (a2[:, :, 0] * 0.299 + a2[:, :, 1] * 0.587 + a2[:, :, 2] * 0.114)[..., None]
        a2 = gray + (a2 - gray) * 0.42
        a2 = np.clip((a2 - 0.5) * 1.05 + 0.50, 0, 1)
        a2 *= np.array([1.0, 0.985, 0.94])

        # 山体阴影
        dpath = os.path.join(DEM, dem + '.npy')
        if os.path.exists(dpath):
            dz = np.load(dpath, mmap_mode='r')
            gx, gy = np.gradient(np.asarray(dz, dtype=np.float32))
            shade = 0.6 + 0.55 * np.clip(1.0 - np.hypot(gx / 900.0, gy / 900.0), 0, 1)
            sh_img = np.asarray(Image.fromarray(shade).resize((wpx, hpx), Image.BILINEAR))
            a2 *= sh_img[..., None]

        a2[:, :, 0] = np.clip(a2[:, :, 0] * 1.04, 0, 1)
        a2[:, :, 2] = np.clip(a2[:, :, 2] * 0.94, 0, 1)

        out = os.path.join(OUT, 'drape_%s.jpg' % name)
        im2 = Image.fromarray((a2 * 255).astype(np.uint8)).filter(
            ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
        im2.save(out, quality=90, optimize=True)
        print('%s %d×%d  %.1f MB' % (name, wpx, hpx, os.path.getsize(out) / 1024 / 1024), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
