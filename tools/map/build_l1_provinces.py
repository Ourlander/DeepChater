# -*- coding: utf-8 -*-
"""给一级地图生成省级多边形（Voronoi 半平面裁剪）。

参考 AoC2 / HOI4：省级多边形是地图的基本单位，国家只是"上色"。
这里用 172 个地点当县治，半平面裁剪出每个省的多边形，
再抽出同政体内部的省界线段（不同政体之间交给国界去画）。

产出 docs/大地图/审查器/l1_provinces.js
"""
import io
import json
import math
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_provinces.js')


def clip_halfplane(poly, ax, ay, bx, by):
    """保留靠近 A 的一侧（A 比 B 更近），用 A、B 的中垂线切。

    poly 为 [[x,y], ...]。返回裁剪后的多边形。
    """
    out = []
    nx, ny = bx - ax, by - ay          # 从中垂线指向 B 的法向
    # 判定：到 A 更近 <=> (p-A)·n <= |AB|²/2
    cx = (ax + bx) / 2.0
    cy = (ay + by) / 2.0

    def side(p):
        return (p[0] - cx) * nx + (p[1] - cy) * ny   # <0 表示更近 A

    for i in range(len(poly)):
        cur = poly[i]
        prv = poly[i - 1]
        sc, sp = side(cur), side(prv)
        if sc <= 0:
            if sp > 0:
                # 从外到内，求交点
                t = sp / (sp - sc) if (sp - sc) != 0 else 0
                out.append([prv[0] + (cur[0] - prv[0]) * t, prv[1] + (cur[1] - prv[1]) * t])
            out.append(cur)
        elif sp <= 0:
            t = sp / (sp - sc) if (sp - sc) != 0 else 0
            out.append([prv[0] + (cur[0] - prv[0]) * t, prv[1] + (cur[1] - prv[1]) * t])
    return out


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(DATA, 'map_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']

    W, E = b['west'] - 12, b['east'] + 12
    S, N = b['south'] - 8, b['north'] + 8
    box = [[W, S], [E, S], [E, N], [W, N]]

    # 用程序化抖动把省撒密：每个地点周围再生成 2 个子省治所。
    # 这是艺术化创造，不是史料；但能让地图密度接近 AoC2 的省格。
    import random

    def stable_hash(s):
        h = 0
        for ch in s:
            h = (h * 131 + ord(ch)) & 0xFFFFFFFF
        return h

    seeds = []
    for l in locs:
        seeds.append(dict(lon=l['lon'], lat=l['lat'], name=l['name_zh'],
                          polity=l['polity_id'], parent=l['id'], kind='seat'))
        rng = random.Random(stable_hash(l['id']))
        for k in range(4):
            ang = rng.uniform(0, 2 * math.pi)
            rad = 0.22 + rng.random() * 0.22
            lon = l['lon'] + rad * math.cos(ang) / max(0.3, math.cos(math.radians(l['lat'])))
            lat = l['lat'] + rad * math.sin(ang)
            seeds.append(dict(lon=lon, lat=lat, name=l['name_zh'],
                              polity=l['polity_id'], parent=l['id'], kind='sub'))

    cells = []
    for i, li in enumerate(seeds):
        poly = [list(p) for p in box]
        for j, lj in enumerate(seeds):
            if i == j:
                continue
            poly = clip_halfplane(poly, li['lon'], li['lat'], lj['lon'], lj['lat'])
            if not poly:
                break
        cells.append(poly)

    # 抽省界：把每个省的多边形边离散成点键，两个省共享的边即省界
    def key(p):
        return (round(p[0], 3), round(p[1], 3))

    edge_owner = {}
    for i, li in enumerate(seeds):
        poly = cells[i]
        for k in range(len(poly)):
            a = key(poly[k])
            c = key(poly[(k + 1) % len(poly)])
            if a == c:
                continue
            e = tuple(sorted([a, c]))
            edge_owner.setdefault(e, []).append(i)

    borders = []
    for e, owners in edge_owner.items():
        if len(owners) != 2:
            continue
        a, c = owners
        if seeds[a]['polity'] != seeds[c]['polity']:
            continue
        borders.append([[e[0][0], e[0][1]], [e[1][0], e[1][1]]])

    provinces = []
    for i, si in enumerate(seeds):
        provinces.append(dict(
            id=(si['parent'] if si['kind'] == 'seat' else '%s_%d' % (si['parent'], i)),
            n=si['name'], pol=si['polity'], kind=si['kind'],
            cell=[[round(p[0], 3), round(p[1], 3)] for p in cells[i]],
        ))

    borders.sort()
    doc = dict(note='一级省级多边形：172 个地点为县治的 Voronoi 划分（艺术化推测，非史料）',
               provinces=provinces, borders=borders)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_provinces.py 生成，勿手改\nwindow.L1_PROVINCES = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('省 %d 个，内部省界 %d 段，%.0f KB'
          % (len(provinces), len(borders), os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
