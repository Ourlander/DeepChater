# -*- coding: utf-8 -*-
"""计算政体与行省边界线，供 3D 场景画成贴地色带。

思路：在墨卡托归一化空间里铺网格，每格取最近地点 → 得行省 / 政体；
相邻格归属不同即为边界，输出该公共边的经纬度端点。
边界落在海上的段会被高程过滤掉。

产出 docs/大地图/toscana/terrain/borders.json
"""
import io
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')

N = 520  # 网格分辨率


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def unmerc(y):
    return math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2)


def main():
    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(T, 'data', 'provinces.json'), encoding='utf-8') as f:
        provinces = json.load(f)
    with io.open(os.path.join(T, 'terrain', 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    hm = np.load(os.path.join(T, 'terrain', 'heightmap.npy'))
    hh, hw = hm.shape

    prov_index = {p['id']: i for i, p in enumerate(provinces)}
    prov_polity = [p['polity_id'] for p in provinces]

    lon_w, lon_e, lat_s, lat_n = b['west'], b['east'], b['south'], b['north']
    my_n, my_s = merc(lat_n), merc(lat_s)

    def to_norm(lon, lat):
        return ((lon - lon_w) / (lon_e - lon_w), (my_n - merc(lat)) / (my_n - my_s))

    def to_lonlat(nx, ny):
        return (lon_w + nx * (lon_e - lon_w), unmerc(my_n - ny * (my_n - my_s)))

    pts = []
    for l in locs:
        nx, ny = to_norm(l['lon'], l['lat'])
        pts.append((nx, ny, prov_index[l['province_id']]))
    xy = np.array([[p[0], p[1]] for p in pts])
    pi = np.array([p[2] for p in pts], dtype=np.int16)

    gx = (np.arange(N) + 0.5) / N
    gy = (np.arange(N) + 0.5) / N
    X, Y = np.meshgrid(gx, gy)
    d = (X[..., None] - xy[:, 0]) ** 2 + (Y[..., None] - xy[:, 1]) ** 2
    grid = pi[np.argmin(d, axis=2)]
    polity_of = np.array(prov_polity, dtype=object)
    pol_grid = polity_of[grid]

    def elev_at(nx, ny):
        i = min(hw - 1, max(0, int(nx * (hw - 1))))
        j = min(hh - 1, max(0, int(ny * (hh - 1))))
        return int(hm[j, i])

    polity_seg, province_seg = [], []

    for j in range(N - 1):
        for i in range(N - 1):
            a = grid[j, i]
            # 右边界
            if grid[j, i + 1] != a:
                nx, ny0, ny1 = (i + 1) / N, j / N, (j + 1) / N
                if elev_at(nx, (ny0 + ny1) / 2) > 0:
                    seg = [to_lonlat(nx, ny0), to_lonlat(nx, ny1)]
                    province_seg.append(seg)
                    if pol_grid[j, i + 1] != pol_grid[j, i]:
                        polity_seg.append(dict(seg=seg, a=str(pol_grid[j, i]),
                                               b=str(pol_grid[j, i + 1])))
            # 下边界
            if grid[j + 1, i] != a:
                nx0, nx1, ny = i / N, (i + 1) / N, (j + 1) / N
                if elev_at((nx0 + nx1) / 2, ny) > 0:
                    seg = [to_lonlat(nx0, ny), to_lonlat(nx1, ny)]
                    province_seg.append(seg)
                    if pol_grid[j + 1, i] != pol_grid[j, i]:
                        polity_seg.append(dict(seg=seg, a=str(pol_grid[j, i]),
                                               b=str(pol_grid[j + 1, i])))

    out = dict(
        projection='mercator',
        bounds=b,
        polity=polity_seg,
        province=province_seg,
    )
    path = os.path.join(T, 'terrain', 'borders.json')
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False)
    print('政体边界段 %d，行省边界段 %d' % (len(polity_seg), len(province_seg)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
