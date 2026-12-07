# -*- coding: utf-8 -*-
"""全欧二级省格 LOD2：把一级的 860 个省各自再切成 4 份。

为什么不在全局重新撒点：860→3440 个种子做两两半平面裁剪是 1200 万次，
Python 要跑十几分钟。按父格内部再切，每次只和 3 个兄弟点比较，快得多。

产出 docs/大地图/审查器/l1_provinces_lod2.js
"""
import io
import json
import math
import os
import random
import sys

ROOT = r'F:\文艺复兴游戏开发'
SRC = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_provinces.js')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_provinces_lod2.js')
SPLIT = 4          # 每个父格切成 4 份
MIN_AREA = 0.02    # 太小不再切（平方度）


def stable_hash(s):
    h = 0
    for ch in s:
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h


def area(poly):
    s = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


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


def load_level1():
    text = io.open(SRC, encoding='utf-8').read()
    i = text.index('{')
    doc = json.loads(text[i:].rstrip().rstrip(';'))
    return doc


def main():
    doc = load_level1()
    cells = doc['provinces']

    out_cells = []
    borders = []
    for idx, pv in enumerate(cells):
        poly = pv.get('cell') or []
        if len(poly) < 3:
            continue
        a = area(poly)
        if a < MIN_AREA:
            out_cells.append(dict(id=pv['id'], n=pv['n'], pol=pv['pol'],
                                  cell=[[round(p[0], 3), round(p[1], 3)] for p in poly]))
            continue

        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        rng = random.Random(stable_hash(pv['id']))
        seeds = []
        for k in range(SPLIT):
            # 子点落在父格包围盒内，四分区域各取一个，避免堆在一起
            fx = (k % 2) * 0.5 + rng.uniform(0.18, 0.32)
            fy = (k // 2) * 0.5 + rng.uniform(0.18, 0.32)
            seeds.append((x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy))

        sub = []
        for i, si in enumerate(seeds):
            q = [list(p) for p in poly]
            for j, sj in enumerate(seeds):
                if i == j:
                    continue
                q = clip_halfplane(q, si[0], si[1], sj[0], sj[1])
                if not q:
                    break
            sub.append(q)

        for i, q in enumerate(sub):
            if len(q) < 3:
                continue
            out_cells.append(dict(id='%s_%d' % (pv['id'], i), n=pv['n'], pol=pv['pol'],
                                  cell=[[round(p[0], 3), round(p[1], 3)] for p in q]))

        # 子格之间的共享边 = 二级省界
        def key(p):
            return (round(p[0], 3), round(p[1], 3))
        owner = {}
        for i, q in enumerate(sub):
            for k in range(len(q)):
                a1 = key(q[k])
                a2 = key(q[(k + 1) % len(q)])
                if a1 == a2:
                    continue
                owner.setdefault(tuple(sorted([a1, a2])), []).append(i)
        for e, owners in owner.items():
            if len(owners) == 2:
                borders.append([[e[0][0], e[0][1]], [e[1][0], e[1][1]]])

    from border_jitter import smooth_borders
    borders = smooth_borders(borders)
    borders.sort()
    out = dict(note='全欧二级省格 LOD2：每个一级省格再切 4 份（艺术化推测）',
               provinces=out_cells, borders=borders)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_provinces_lod2.py 生成，勿手改\nwindow.L1_PROVINCES_LOD2 = ')
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('LOD2 省格 %d 个，内部省界 %d 段，%.0f KB'
          % (len(out_cells), len(borders), os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
