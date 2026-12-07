# -*- coding: utf-8 -*-
"""托斯卡纳范围的细省格（第二级 LOD）。

一级省格在 860 个、覆盖全欧，放大到 100 km 级就只剩几块大格子。
这里用托斯卡纳的 87 个地点为中心、每个再撒 4 个子省，得到约 400 个细格，
只在视野 400 km 以内使用，让缩放是"越来越细"而不是"放大同一张图"。

产出 docs/大地图/审查器/l1_provinces_fine.js
"""
import io
import json
import math
import os
import random
import sys

ROOT = r'F:\文艺复兴游戏开发'
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_provinces_fine.js')

BBOX = (9.4, 42.1, 12.9, 44.8)   # 托斯卡纳及周边
SUB = 4


def clip_halfplane(poly, ax, ay, bx, by):
    out = []
    nx, ny = bx - ax, by - ay
    cx, cy = (ax + bx) / 2.0, (ay + by) / 2.0

    def side(p):
        return (p[0] - cx) * nx + (p[1] - cy) * ny

    for i in range(len(poly)):
        cur = poly[i]
        prv = poly[i - 1]
        sc, sp = side(cur), side(prv)
        if sc <= 0:
            if sp > 0:
                t = sp / (sp - sc) if (sp - sc) else 0
                out.append([prv[0] + (cur[0] - prv[0]) * t, prv[1] + (cur[1] - prv[1]) * t])
            out.append(cur)
        elif sp <= 0:
            t = sp / (sp - sc) if (sp - sc) else 0
            out.append([prv[0] + (cur[0] - prv[0]) * t, prv[1] + (cur[1] - prv[1]) * t])
    return out


def main():
    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)

    def stable_hash(s):
        h = 0
        for ch in s:
            h = (h * 131 + ord(ch)) & 0xFFFFFFFF
        return h

    W, E, S, N = BBOX
    seeds = []
    for l in locs:
        seeds.append(dict(lon=l['lon'], lat=l['lat'], name=l['name_zh'],
                          pol=l['polity_id'], parent=l['id'], kind='seat'))
        rng = random.Random(stable_hash(l['id']))
        for k in range(SUB):
            ang = rng.uniform(0, 2 * math.pi)
            rad = 0.03 + rng.random() * 0.05
            seeds.append(dict(
                lon=l['lon'] + rad * math.cos(ang) / max(0.3, math.cos(math.radians(l['lat']))),
                lat=l['lat'] + rad * math.sin(ang),
                name=l['name_zh'], pol=l['polity_id'], parent=l['id'], kind='sub'))

    box = [[W, S], [E, S], [E, N], [W, N]]
    cells = []
    for i, si in enumerate(seeds):
        poly = [list(p) for p in box]
        for j, sj in enumerate(seeds):
            if i == j:
                continue
            poly = clip_halfplane(poly, si['lon'], si['lat'], sj['lon'], sj['lat'])
            if not poly:
                break
        cells.append(poly)

    def key(p):
        return (round(p[0], 3), round(p[1], 3))

    owner = {}
    for i, poly in enumerate(cells):
        for k in range(len(poly)):
            a = key(poly[k])
            c = key(poly[(k + 1) % len(poly)])
            if a == c:
                continue
            owner.setdefault(tuple(sorted([a, c])), []).append(i)

    borders = []
    for e, os_ in owner.items():
        if len(os_) != 2:
            continue
        a, c = os_
        if seeds[a]['pol'] != seeds[c]['pol']:
            continue
        borders.append([[e[0][0], e[0][1]], [e[1][0], e[1][1]]])

    provinces = [dict(id='%s_%d' % (si['parent'], i), n=si['name'], pol=si['pol'],
                      cell=[[round(p[0], 3), round(p[1], 3)] for p in cells[i]])
                 for i, si in enumerate(seeds)]

    borders.sort()
    doc = dict(note='托斯卡纳细省格（87 地点 + 每点 4 子省，艺术化推测）',
               bbox=list(BBOX), provinces=provinces, borders=borders)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_provinces_fine.py 生成，勿手改\nwindow.L1_PROVINCES_FINE = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('细省格 %d 个，内部省界 %d 段，%.0f KB'
          % (len(provinces), len(borders), os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
