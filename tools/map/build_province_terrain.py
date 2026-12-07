# -*- coding: utf-8 -*-
"""地形加权的行省划分（替代直线 Voronoi）。

思路：在墨卡托网格上做多源 Dijkstra，从各地点出发，翻越高差要付更高代价，
于是边界自然沿山脊、河谷走，而不是两点连线。

产出：
  terrain/province_merc.npz   墨卡托网格上的行省/政体标签（3D 边界用）
  terrain/province_lcc.npz    投影到 2D 地图网格上的行省标签（2D 填充用）
"""
import heapq
import io
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
LCC = dict(lat1=35.0, lat2=65.0, lat0=50.0, lon0=15.0)
GRID = 520          # 墨卡托网格
LCC_GRID = (300, 200)  # 2D 地图网格（与 2D 渲染的 300x200 一致）


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def _lcc():
    a = 6378137.0
    e = math.sqrt(1 - (6356752.314245 / a) ** 2)
    lat1, lat2, lat0, lon0 = (math.radians(LCC[k]) for k in ('lat1', 'lat2', 'lat0', 'lon0'))

    def m(p):
        return math.cos(p) / math.sqrt(1 - e * e * math.sin(p) ** 2)

    def t(p):
        return math.tan(math.pi / 4 - p / 2) / ((1 - e * math.sin(p)) / (1 + e * math.sin(p))) ** (e / 2)

    n = (math.log(m(lat1)) - math.log(m(lat2))) / (math.log(t(lat1)) - math.log(t(lat2)))
    F = m(lat1) / (n * t(lat1) ** n)
    return dict(a=a, e=e, n=n, F=F, rho0=a * F * t(lat0) ** n, lon0=lon0)


C = _lcc()


def proj(lon, lat):
    phi, lam = math.radians(lat), math.radians(lon)
    t = math.tan(math.pi / 4 - phi / 2) / ((1 - C['e'] * math.sin(phi)) / (1 + C['e'] * math.sin(phi))) ** (C['e'] / 2)
    rho = C['a'] * C['F'] * t ** C['n']
    th = C['n'] * (lam - C['lon0'])
    return rho * math.sin(th), C['rho0'] - rho * math.cos(th)


def main():
    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(T, 'data', 'provinces.json'), encoding='utf-8') as f:
        provinces = json.load(f)
    with io.open(os.path.join(T, 'terrain', 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    hm = np.load(os.path.join(T, 'terrain', 'heightmap.npy')).astype(np.float32)

    prov_idx = {p['id']: i for i, p in enumerate(provinces)}
    prov_pol = [p['polity_id'] for p in provinces]

    # DEM 的坡度代价
    gh, gw = hm.shape
    gy, gx = np.gradient(hm)
    slope = np.sqrt(gx * gx + gy * gy)
    slope = slope / (np.percentile(slope, 95) or 1.0)
    cost = np.clip(1.0 + 7.0 * np.clip(slope, 0, 1.5), 1.0, 12.0)

    # 墨卡托网格 ← DEM：把 DEM 代价重采样到网格
    G = GRID
    GH = int(G * hm.shape[0] / hm.shape[1])
    yi = (np.arange(GH) * (gh - 1) / (GH - 1)).astype(int)
    xi = (np.arange(G) * (gw - 1) / (G - 1)).astype(int)
    cost_g = cost[np.ix_(yi, xi)]

    labels = np.full((GH, G), -1, dtype=np.int16)
    dist = np.full((GH, G), np.inf, dtype=np.float32)

    mn, ms = merc(b['north']), merc(b['south'])
    heap = []
    for l in locs:
        nx = (l['lon'] - b['west']) / (b['east'] - b['west'])
        ny = (mn - merc(l['lat'])) / (mn - ms)
        i = min(G - 1, max(0, int(nx * (G - 1))))
        j = min(GH - 1, max(0, int(ny * (GH - 1))))
        p = prov_idx[l['province_id']]
        if dist[j, i] > 0:
            dist[j, i] = 0.0
            labels[j, i] = p
            heapq.heappush(heap, (0.0, j, i))

    # 多源 Dijkstra
    nbrs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    while heap:
        d, j, i = heapq.heappop(heap)
        if d > dist[j, i]:
            continue
        lab = labels[j, i]
        for dj, di in nbrs:
            nj, ni = j + dj, i + di
            if nj < 0 or ni < 0 or nj >= GH or ni >= G:
                continue
            step = cost_g[nj, ni] * (1.0 if dj == 0 or di == 0 else 1.414)
            nd = d + step
            if nd < dist[nj, ni] - 1e-6:
                dist[nj, ni] = nd
                labels[nj, ni] = lab
                heapq.heappush(heap, (nd, nj, ni))

    np.savez_compressed(os.path.join(T, 'terrain', 'province_merc.npz'),
                        labels=labels, dist=dist.astype(np.float32),
                        grid=np.array([GH, G]))

    # 散射到 2D 地图的 LCC 网格
    lw, lh = LCC_GRID
    lcc = np.full((lh, lw), -1, dtype=np.int16)
    # LCC 图幅边界
    corners = [proj(b['west'], b['south']), proj(b['east'], b['north']),
               proj(b['west'], b['north']), proj(b['east'], b['south'])]
    x0 = min(c[0] for c in corners)
    x1 = max(c[0] for c in corners)
    y0 = min(c[1] for c in corners)
    y1 = max(c[1] for c in corners)

    for j in range(GH):
        lat = math.degrees(2 * math.atan(math.exp(mn - (j + 0.5) / GH * (mn - ms))) - math.pi / 2)
        for i in range(G):
            lon = b['west'] + (i + 0.5) / G * (b['east'] - b['west'])
            px, py = proj(lon, lat)
            u = (px - x0) / (x1 - x0)
            v = 1.0 - (py - y0) / (y1 - y0)
            ci = int(u * (lw - 1))
            cj = int(v * (lh - 1))
            if 0 <= ci < lw and 0 <= cj < lh:
                lcc[cj, ci] = labels[j, i]

    # 补洞：未覆盖的格子从邻居扩散填充（不用 scipy）
    for _ in range(200):
        holes = lcc < 0
        if not holes.any():
            break
        new = lcc.copy()
        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s = np.roll(lcc, (dj, di), axis=(0, 1))
            m = holes & (s >= 0) & (new < 0)
            new[m] = s[m]
        if np.array_equal(new, lcc):
            break
        lcc = new
    np.savez_compressed(os.path.join(T, 'terrain', 'province_lcc.npz'),
                        labels=lcc, grid=np.array([lh, lw]))

    covered = float((lcc >= 0).mean())
    print('墨卡托网格 %dx%d，LCC 网格 %dx%d，2D 覆盖 %.1f%%'
          % (GH, G, lh, lw, covered * 100))
    print('已输出 province_merc.npz / province_lcc.npz')
    return 0


if __name__ == '__main__':
    sys.exit(main())
