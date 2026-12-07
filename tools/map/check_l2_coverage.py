# -*- coding: utf-8 -*-
"""校验二级细节是否真的覆盖全欧（不是只有托斯卡纳）。

检查四类数据的地理范围与数量：
  省格（LOD1/LOD2）、道路、水系、聚落
用法：python tools/map/check_l2_coverage.py
"""
import io
import json
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')

# 期望覆盖：省格/水系/聚落要覆盖到图幅边缘；
# 道路只存在于已知城市之间，所以按最北/最西城市（特隆赫姆 63.4N、里斯本 -9.1E）定阈值。
NEED = dict(west=-9.0, east=39.0, south=30.1, north=63.0)


def load(name, key):
    with io.open(os.path.join(V, name), encoding='utf-8') as f:
        text = f.read()
    i = text.index('{')
    return json.loads(text[i:].rstrip().rstrip(';'))


def extent(points):
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    return min(lons), max(lons), min(lats), max(lats)


def main():
    errors = []

    p1 = load('l1_provinces.js', 'provinces')['provinces']
    p2 = load('l1_provinces_lod2.js', 'provinces')['provinces']
    roads = load('l1_roads.js', 'roads')['roads']
    water = load('l1_water.js', 'water')
    places = load('l1_places.js', 'places')['places']

    pts1 = [pt for pv in p1 for pt in pv['cell']]
    pts2 = [pt for pv in p2 for pt in pv['cell']]
    ptsr = [pt for r in roads for pt in r['pts']]
    ptsw = [pt for r in water['rivers'] for pt in r['pts']]
    ptsw += [pt for ring in water['lakes'] for pt in ring]
    ptsp = [[p['lon'], p['lat']] for p in places]

    rows = [
        ('一级省格', p1, pts1, 800),
        ('二级省格', p2, pts2, 3000),
        ('道路', roads, ptsr, 500),
        ('水系', water['rivers'], ptsw, 150),
        ('聚落', places, ptsp, 1000),
    ]

    for name, items, pts, min_count in rows:
        w, e, s, n = extent(pts)
        ok_count = len(items) >= min_count
        ok_area = w <= NEED['west'] and e >= NEED['east'] and s <= NEED['south'] and n >= NEED['north']
        print('%-8s 数量 %5d（需 ≥%d）%s  经度 %.1f–%.1f  纬度 %.1f–%.1f  %s'
              % (name, len(items), min_count, 'OK' if ok_count else '不足',
                 w, e, s, n, '覆盖达标' if ok_area else '覆盖不足'))
        if not ok_count:
            errors.append('%s 数量不足：%d < %d' % (name, len(items), min_count))
        if not ok_area:
            errors.append('%s 未覆盖全欧：%.1f–%.1fE / %.1f–%.1fN'
                          % (name, w, e, s, n))

    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条：四类二级细节均覆盖全欧')
    return 0


if __name__ == '__main__':
    sys.exit(main())
