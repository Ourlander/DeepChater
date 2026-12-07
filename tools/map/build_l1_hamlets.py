# -*- coding: utf-8 -*-
"""从二级省格生成"无名小聚落"点位（只画点，不编名字）。

目的：二级放大后要有聚落密度，但编造地名会污染史料。
所以只从每个省格取一个代表点，当作村落/农庄的点位，界面不标名字。

产出 docs/大地图/审查器/l1_hamlets.js
"""
import io
import json
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
SRC = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_provinces_lod2.js')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_hamlets.js')


def centroid(poly):
    a = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        cross = x0 * y1 - x1 * y0
        a += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(a) < 1e-12:
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        return sum(xs) / len(xs), sum(ys) / len(ys)
    a *= 0.5
    return cx / (6 * a), cy / (6 * a)


def main():
    text = io.open(SRC, encoding='utf-8').read()
    i = text.index('{')
    doc = json.loads(text[i:].rstrip().rstrip(';'))

    pts = []
    for pv in doc['provinces']:
        c = pv.get('cell') or []
        if len(c) < 3:
            continue
        lon, lat = centroid(c)
        pts.append([round(lon, 4), round(lat, 4)])

    pts.sort()
    out = dict(note='无名小聚落点位：每个二级省格一个代表点，仅用于视觉密度，不是史料',
               places=pts)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_hamlets.py 生成，勿手改\nwindow.L1_HAMLETS = ')
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('小聚落点位 %d 个，%.0f KB' % (len(pts), os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
