# -*- coding: utf-8 -*-
"""把地形分层（splat）与山体阴影按 LCC 反投影采样，合成 2D 地图的地表底图。

原来的 2D 地形层是用 87 个地点的生物群系颜色插值出来的，所以平、糊、偏色。
这里直接用 DEM 派生的 splat 权重（草/岩/泥/沙）+ hillshade 合成，
2D 与 3D 用的是同一套地表分类。

产出 terrain/terrain_lcc.png（1200×800）
"""
import importlib.util
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
TERRAIN = os.path.join(T, 'terrain')
GW, GH = 1200, 800

# 与 3D 一致的四种地表基色
COLORS = {
    'grass': (104, 128, 70),
    'rock': (132, 126, 114),
    'dirt': (128, 104, 74),
    'sand': (206, 192, 158),
}


def merc(deg):
    return np.log(np.tan(np.pi / 4 + np.radians(deg) / 2))


def build_sampler(btm, bounds):
    """返回 (lon, lat) 网格，对应 LCC 图幅的每个像素。"""
    C = btm._C
    CX0, CY0, SCALE, OFFX, OFFY = btm.CX0, btm.CY0, btm.SCALE, btm.OFFX, btm.OFFY
    W, H = btm.WIDTH, btm.HEIGHT
    xs = (np.arange(GW) + 0.5) / GW * W
    ys = (np.arange(GH) + 0.5) / GH * H
    gx, gy = np.meshgrid(xs, ys)
    x = (gx - OFFX) / SCALE + CX0
    y = (H - gy - OFFY) / SCALE + CY0

    rho = np.sign(C['n']) * np.sqrt(x ** 2 + (C['rho0'] - y) ** 2)
    theta = np.arctan2(x, C['rho0'] - y)
    t = np.power(np.maximum(rho, 1e-9) / (C['a'] * C['F']), 1.0 / C['n'])
    phi = np.pi / 2 - 2 * np.arctan(t)
    for _ in range(8):
        e = C['e']
        phi = np.pi / 2 - 2 * np.arctan(
            t * np.power((1 - e * np.sin(phi)) / (1 + e * np.sin(phi)), e / 2))
    lon = np.degrees(theta / C['n'] + C['lon0'])
    lat = np.degrees(phi)
    return lon, lat


def main():
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    splat = np.asarray(Image.open(os.path.join(TERRAIN, 'splat.png')).convert('RGBA'),
                       dtype=np.float32) / 255.0
    hs = Image.open(os.path.join(TERRAIN, 'hillshade_lcc.png')).convert('L').resize(
        (GW, GH), Image.BILINEAR)
    shade = np.asarray(hs, dtype=np.float32) / 255.0

    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)
    lon, lat = build_sampler(btm, b)

    hh, hw = splat.shape[:2]
    mn, ms = merc(b['north']), merc(b['south'])
    fi = (lon - b['west']) / (b['east'] - b['west']) * (hw - 1)
    fj = (mn - merc(lat)) / (mn - ms) * (hh - 1)
    inside = (fi >= 0) & (fi <= hw - 1.001) & (fj >= 0) & (fj <= hh - 1.001)
    fi = np.clip(fi, 0, hw - 1.001)
    fj = np.clip(fj, 0, hh - 1.001)
    i0 = fi.astype(int)
    j0 = fj.astype(int)
    wi = fi - i0
    wj = fj - j0

    def sample(chan):
        return (chan[j0, i0] * (1 - wi) * (1 - wj) + chan[j0, i0 + 1] * wi * (1 - wj) +
                chan[j0 + 1, i0] * (1 - wi) * wj + chan[j0 + 1, i0 + 1] * wi * wj)

    weights = [sample(splat[..., k]) for k in range(4)]
    total = np.maximum(sum(weights), 1e-6)
    weights = [w / total for w in weights]

    rgb = np.zeros((GH, GW, 3), dtype=np.float32)
    for w, name in zip(weights, ('grass', 'rock', 'dirt', 'sand')):
        rgb += w[..., None] * np.array(COLORS[name], dtype=np.float32)

    # 山体阴影：0.60–1.16 的明暗，外圈给中性值
    fac = 0.60 + 0.56 * shade
    rgb = rgb * fac[..., None]
    # 图幅角落落在 DEM 范围外：用中性土色平涂，避免夹边缘产生条纹
    # 图幅比 3D 高程宽：范围外改用宽高程（z9）按高度上色，避免平涂
    wide_np = os.path.join(TERRAIN, 'heightmap_wide.npy')
    wide_meta = os.path.join(TERRAIN, 'heightmap_wide_meta.json')
    if os.path.exists(wide_np) and os.path.exists(wide_meta):
        whm = np.load(wide_np).astype(np.float32)
        with io.open(wide_meta, encoding='utf-8') as f:
            wb = json.load(f)['bounds']
        wh, ww = whm.shape
        wmn, wms = merc(wb['north']), merc(wb['south'])
        wfi = (lon - wb['west']) / (wb['east'] - wb['west']) * (ww - 1)
        wfj = (wmn - merc(lat)) / (wmn - wms) * (wh - 1)
        wfi = np.clip(wfi, 0, ww - 1.001)
        wfj = np.clip(wfj, 0, wh - 1.001)
        wi0, wj0 = wfi.astype(int), wfj.astype(int)
        wwi, wwj = wfi - wi0, wfj - wj0
        welev = (whm[wj0, wi0] * (1 - wwi) * (1 - wwj) +
                 whm[wj0, wi0 + 1] * wwi * (1 - wwj) +
                 whm[wj0 + 1, wi0] * (1 - wwi) * wwj +
                 whm[wj0 + 1, wi0 + 1] * wwi * wwj)
        k = np.clip(welev / 1600.0, 0, 1)[..., None]
        low_c = np.array((108, 128, 74), dtype=np.float32)
        high_c = np.array((142, 134, 122), dtype=np.float32)
        wide_rgb = low_c + (high_c - low_c) * k
        wide_rgb = wide_rgb * fac[..., None]
        rgb = np.where(inside[..., None], rgb, wide_rgb)
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    out.save(os.path.join(TERRAIN, 'terrain_lcc.png'))
    print('已输出 terrain_lcc.png（%dx%d）' % (GW, GH))
    return 0


if __name__ == '__main__':
    sys.exit(main())
