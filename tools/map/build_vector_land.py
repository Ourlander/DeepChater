# -*- coding: utf-8 -*-
"""导出一级地图的陆地轮廓（简化后的经纬度环）。

一级图改成始终矢量后，需要一个不糊的陆地底：海面 + 陆地填充 + 海岸线。
数据来自 ne_50m_land，经 Douglas–Peucker 简化，只保留一级图范围内的环。

产出 docs/大地图/审查器/l1_land.js
"""
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAND = os.path.join(ROOT, 'tools', 'map', 'source', 'ne_50m_land.geojson')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_land.js')

EPS = 0.02          # 简化容差（度）
MIN_EXTENT = 0.08   # 小于这个尺度的环丢弃（碎岛）


def rings_of(geom):
    if geom['type'] == 'Polygon':
        return [geom['coordinates'][0]]
    if geom['type'] == 'MultiPolygon':
        return [p[0] for p in geom['coordinates']]
    return []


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
        if L < 1e-12:
            d = math.hypot(px - ax, py - ay)
        else:
            d = abs(dy * px - dx * py + bx * ay - by * ax) / L
        if d > best:
            best, idx = d, i
    if best <= eps:
        return [pts[0], pts[-1]]
    return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)


def clip_poly(pts, x0, y0, x1, y1):
    """Sutherland-Hodgman：把环裁到图幅矩形内。

    不裁的话，跨 180° 的环投影后会横跨整个画面，把海面也涂成陆地色。
    """
    def clip_edge(poly, inside, intersect):
        out = []
        for i, cur in enumerate(poly):
            prev = poly[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(intersect(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(intersect(prev, cur))
        return out

    def ix(x):
        return lambda a, b: (x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) if b[0] != a[0] else a[1])

    def iy(y):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) if b[1] != a[1] else a[0], y)

    poly = list(pts)
    poly = clip_edge(poly, lambda p: p[0] >= x0, ix(x0))
    if not poly:
        return []
    poly = clip_edge(poly, lambda p: p[0] <= x1, ix(x1))
    if not poly:
        return []
    poly = clip_edge(poly, lambda p: p[1] >= y0, iy(y0))
    if not poly:
        return []
    poly = clip_edge(poly, lambda p: p[1] <= y1, iy(y1))
    return poly


def main():
    with io.open(META, encoding='utf-8') as f:
        b = json.load(f)['bounds']
    with io.open(LAND, encoding='utf-8') as f:
        land = json.load(f)

    out = []
    for feat in land['features']:
        for ring in rings_of(feat['geometry']):
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            if max(xs) < b['west'] or min(xs) > b['east']:
                continue
            if max(ys) < b['south'] or min(ys) > b['north']:
                continue
            if (max(xs) - min(xs)) < MIN_EXTENT and (max(ys) - min(ys)) < MIN_EXTENT:
                continue
            # 外扩裁剪范围：切线要落在画布之外，否则画面里会出现一条斜的直边
            ring = clip_poly(ring, b['west'] - 60, b['south'] - 35, b['east'] + 60, b['north'] + 35)
            if len(ring) < 4:
                continue
            simp = rdp(ring, EPS)
            if len(simp) < 4:
                continue
            simp = [[round(p[0], 3), round(p[1], 3)] for p in simp]
            # 去掉连续重复点
            clean = []
            for p in simp:
                if not clean or p != clean[-1]:
                    clean.append(p)
            if len(clean) >= 4:
                out.append(clean)

    pts = sum(len(r) for r in out)
    doc = dict(note='一级地图陆地轮廓（Douglas–Peucker 简化，容差 %.2f°）' % EPS,
               rings=out)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_vector_land.py 生成，勿手改\nwindow.L1_LAND = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('陆地环 %d 个，%d 个点，%.0f KB' % (len(out), pts, os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
