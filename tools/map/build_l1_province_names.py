# -*- coding: utf-8 -*-
"""给二级省格起"推测名"：用它最近的有名聚落 + "地区"。

为什么要这么干：CK3/HOI4 的省是有名字的，点击才有意义。我们没有真实县名，
所以用最近城镇命名，并在界面标注"推测"，不冒充史料。

产出 docs/大地图/审查器/l1_province_names.js
"""
import io
import json
import math
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')


def load(name):
    with io.open(os.path.join(V, name), encoding='utf-8') as f:
        t = f.read()
    return json.loads(t[t.index('{'):].rstrip().rstrip(';'))


def main():
    lod2 = load('l1_provinces_lod2.js')['provinces']
    places = load('l1_places.js')['places']

    names = []
    seats = []
    for pv in lod2:
        cell = pv.get('cell') or []
        if not cell:
            names.append('未知地区')
            seats.append(None)
            continue
        cx = sum(p[0] for p in cell) / len(cell)
        cy = sum(p[1] for p in cell) / len(cell)
        best, bestd = None, 1e9
        for q in places:
            dx = (q['lon'] - cx) * math.cos(math.radians(cy))
            dy = q['lat'] - cy
            d = dx * dx + dy * dy
            if d < bestd:
                bestd, best = d, q
        if best and bestd < 0.6 * 0.6:
            names.append(best['n'] + '地区')
            seats.append([best['lon'], best['lat']])
        else:
            names.append('边地')
            seats.append(None)

    doc = dict(note='二级省格的推测名：取最近的有名聚落 + “地区”，不是史料县名',
               names=names, seats=seats)
    out = os.path.join(V, 'l1_province_names.js')
    with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_province_names.py 生成，勿手改\nwindow.L1_PROVINCE_NAMES = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('省名 %d 个，%.0f KB' % (len(names), os.path.getsize(out) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
