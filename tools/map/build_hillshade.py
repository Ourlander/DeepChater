# -*- coding: utf-8 -*-
"""由 DEM 生成山体阴影（hillshade），并投影到 2D 地图的 LCC 网格。

2D 图原来的地形层是用 87 个地点的生物群系颜色插值出来的，所以平、糊。
这里用真实高程算一次光照，叠到 2D 底图上，山脊与河谷就出来了。

做法：对 2D 网格每个像素做 LCC **反投影**得到经纬度，再到 DEM 里双线性采样。
（早先用正向散射 + 补洞会在边缘拉丝、出现接缝。）

产出 terrain/hillshade_lcc.png（600×400，灰度）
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
GRID_W, GRID_H = 900, 600


def merc(deg):
    return np.log(np.tan(np.pi / 4 + np.radians(deg) / 2))


def main():
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']

    # 标准 hillshade：方位 315°、高度角 45°
    dy, dx = np.gradient(hm)
    cellsize = 110.0          # 墨卡托 z10 在 43°N 附近约 110 m/像素
    slope = np.arctan(np.hypot(dx, dy) / cellsize * 2.0)
    aspect = np.arctan2(dy, -dx)
    az, alt = math.radians(315.0), math.radians(45.0)
    shade = (math.sin(alt) * np.cos(slope) +
             math.cos(alt) * np.sin(slope) * np.cos(az - aspect))
    shade = np.clip(shade, 0.0, 1.0)
    shade = (shade - shade.min()) / (shade.max() - shade.min() + 1e-6)

    # 取 2D 地图的投影常量
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)
    W, H = btm.WIDTH, btm.HEIGHT
    C = btm._C
    CX0, CY0, SCALE, OFFX, OFFY = btm.CX0, btm.CY0, btm.SCALE, btm.OFFX, btm.OFFY

    # 网格像素中心 → LCC 平面坐标
    xs = (np.arange(GRID_W) + 0.5) / GRID_W * W
    ys = (np.arange(GRID_H) + 0.5) / GRID_H * H
    gx, gy = np.meshgrid(xs, ys)
    x = (gx - OFFX) / SCALE + CX0
    y = (H - gy - OFFY) / SCALE + CY0

    # LCC 反投影（椭球迭代 8 次）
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

    # 图幅比 3D 高程宽：范围外改用宽高程（z9）兜底，避免出现平涂区
    wide = None
    wide_meta = os.path.join(TERRAIN, 'heightmap_wide_meta.json')
    if os.path.exists(os.path.join(TERRAIN, 'heightmap_wide.npy')) and os.path.exists(wide_meta):
        whm = np.load(os.path.join(TERRAIN, 'heightmap_wide.npy')).astype(np.float32)
        with io.open(wide_meta, encoding='utf-8') as f:
            wb = json.load(f)['bounds']
        wdy, wdx = np.gradient(whm)
        wslope = np.arctan(np.hypot(wdx, wdy) / 220.0 * 2.0)
        waspect = np.arctan2(wdy, -wdx)
        wshade = (math.sin(alt) * np.cos(wslope) +
                  math.cos(alt) * np.sin(wslope) * np.cos(az - waspect))
        wshade = np.clip(wshade, 0.0, 1.0)
        wshade = (wshade - wshade.min()) / (wshade.max() - wshade.min() + 1e-6)
        wide = (wshade, wb)
        print('已载入宽高程 %dx%d' % (whm.shape[1], whm.shape[0]))

    # 双线性采样 DEM
    mn, ms = merc(b['north']), merc(b['south'])
    gh, gw = shade.shape
    fi = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
    fj = (mn - merc(lat)) / (mn - ms) * (gh - 1)
    # LCC 的矩形图幅四角会落到经纬度范围之外，硬夹到边缘会拉出长条纹，
    # 这些区域直接给中性亮度。
    inside = (fi >= 0) & (fi <= gw - 1.001) & (fj >= 0) & (fj <= gh - 1.001)
    fi = np.clip(fi, 0, gw - 1.001)
    fj = np.clip(fj, 0, gh - 1.001)
    i0 = fi.astype(int)
    j0 = fj.astype(int)
    wi = fi - i0
    wj = fj - j0
    v = (shade[j0, i0] * (1 - wi) * (1 - wj) +
         shade[j0, i0 + 1] * wi * (1 - wj) +
         shade[j0 + 1, i0] * (1 - wi) * wj +
         shade[j0 + 1, i0 + 1] * wi * wj)

    v = np.where(inside, v, 0.74)
    if wide is not None:
        wshade, wb = wide
        wh, ww = wshade.shape
        wmn, wms = merc(wb['north']), merc(wb['south'])
        wfi = (lon - wb['west']) / (wb['east'] - wb['west']) * (ww - 1)
        wfj = (wmn - merc(lat)) / (wmn - wms) * (wh - 1)
        wfi = np.clip(wfi, 0, ww - 1.001)
        wfj = np.clip(wfj, 0, wh - 1.001)
        wi0, wj0 = wfi.astype(int), wfj.astype(int)
        wwi, wwj = wfi - wi0, wfj - wj0
        wv = (wshade[wj0, wi0] * (1 - wwi) * (1 - wwj) +
              wshade[wj0, wi0 + 1] * wwi * (1 - wwj) +
              wshade[wj0 + 1, wi0] * (1 - wwi) * wwj +
              wshade[wj0 + 1, wi0 + 1] * wwi * wwj)
        v = np.where(inside, v, wv)

    img = Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8), 'L')
    img.save(os.path.join(TERRAIN, 'hillshade_lcc.png'))
    print('已输出 hillshade_lcc.png（%dx%d）' % (GRID_W, GRID_H))
    return 0


if __name__ == '__main__':
    sys.exit(main())
