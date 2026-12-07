# -*- coding: utf-8 -*-
"""导出一级地图的水系（河流与湖泊），来自 Natural Earth 50m。

注意：这是**现代**水系，不是 1450 年实况——河道会摆动、有些湖泊是后来排干的。
界面图例必须注明，不能当成史料。

产出 docs/大地图/审查器/l1_water.js
"""
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'tools', 'map', 'source')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_water.js')

EPS = 0.02
MARGIN = 20
MIN_LAKE_EXTENT = 0.06


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    ax, ay = pts[0]
    bx, by = pts[-1]
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    idx, best = -1, -1.0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = math.hypot(px - ax, py - ay) if L < 1e-12 else \
            abs(dy * px - dx * py + bx * ay - by * ax) / L
        if d > best:
            best, idx = d, i
    if best <= eps:
        return [pts[0], pts[-1]]
    return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)


def clean(pts):
    out = []
    for p in pts:
        q = [round(p[0], 3), round(p[1], 3)]
        if not out or q != out[-1]:
            out.append(q)
    return out


def in_bounds(pts, b, margin):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return not (max(xs) < b['west'] - margin or min(xs) > b['east'] + margin
                or max(ys) < b['south'] - margin or min(ys) > b['north'] + margin)


def main():
    with io.open(META, encoding='utf-8') as f:
        b = json.load(f)['bounds']

    with io.open(os.path.join(SRC, 'ne_50m_rivers_lake_centerlines.geojson'), encoding='utf-8') as f:
        rivers_doc = json.load(f)
    with io.open(os.path.join(SRC, 'ne_50m_lakes.geojson'), encoding='utf-8') as f:
        lakes_doc = json.load(f)

    rivers = []
    for feat in rivers_doc['features']:
        props = feat['properties']
        if props.get('featurecla') == 'Lake Centerline':
            continue
        geom = feat['geometry']
        lines = geom['coordinates'] if geom['type'] == 'MultiLineString' else [geom['coordinates']]
        for line in lines:
            if len(line) < 3 or not in_bounds(line, b, MARGIN):
                continue
            simp = clean(rdp(line, EPS))
            if len(simp) < 3:
                continue
            rank = int(props.get('scalerank') or 6)
            rivers.append(dict(pts=simp, rank=rank))

    lakes = []
    for feat in lakes_doc['features']:
        geom = feat['geometry']
        rings = [p[0] for p in geom['coordinates']] if geom['type'] == 'MultiPolygon' \
            else [geom['coordinates'][0]]
        for ring in rings:
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            if (max(xs) - min(xs)) < MIN_LAKE_EXTENT and (max(ys) - min(ys)) < MIN_LAKE_EXTENT:
                continue
            if not in_bounds(ring, b, MARGIN):
                continue
            simp = clean(rdp(ring, EPS))
            if len(simp) >= 4:
                lakes.append(simp)

    rivers.sort(key=lambda r: (r['rank'], r['pts'][0][0], r['pts'][0][1]))
    lakes.sort(key=lambda r: (-len(r), r[0][0], r[0][1]))

    doc = dict(
        note='水系来自 Natural Earth 50m，是**现代**河湖，非 1450 年实况，仅作视觉参考',
        rivers=rivers,
        lakes=lakes,
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_vector_water.py 生成，勿手改\nwindow.L1_WATER = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('河流 %d 条，湖泊 %d 个，%.0f KB'
          % (len(rivers), len(lakes), os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
