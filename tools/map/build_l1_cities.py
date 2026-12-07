# -*- coding: utf-8 -*-
"""导出一级地图的城市标签数据（首府 / 城市 / 港口）。

一级图之前只画政体名与首府圆点，缺少城市名。城市太多会挤，
所以带 lod_min_zoom：缩得太远时只显示首府，放大后逐步显示城市与港口。

产出 docs/大地图/审查器/l1_cities.js
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_cities.js')

# 类型 -> 在多少公里视野下开始显示
VISIBLE_KM = {'capital': 100000, 'city': 2600, 'port': 2200, 'town': 1400}


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        pols = {p['id']: p for p in json.load(f)}

    # 政体规模：用该政体的地点数当权重，用于首府限量
    pol_n = {}
    for l in locs:
        pol_n[l['polity_id']] = pol_n.get(l['polity_id'], 0) + 1

    out = []
    for l in locs:
        if l['type'] not in VISIBLE_KM:
            continue
        out.append(dict(
            id=l['id'], n=l['name_zh'], t=l['type'],
            lon=round(l['lon'], 4), lat=round(l['lat'], 4),
            km=VISIBLE_KM[l['type']],
            pol=pols.get(l['polity_id'], {}).get('name_zh', ''),
            pn=pol_n.get(l['polity_id'], 0),
        ))
    out.sort(key=lambda x: x['id'])
    doc = dict(note='一级城市标签：km = 视野宽度小于该值时显示', cities=out)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_cities.py 生成，勿手改\nwindow.L1_CITIES = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('城市 %d 个（首府 %d / 城市 %d / 港口 %d / 镇 %d），%.0f KB' % (
        len(out),
        sum(1 for c in out if c['t'] == 'capital'),
        sum(1 for c in out if c['t'] == 'city'),
        sum(1 for c in out if c['t'] == 'port'),
        sum(1 for c in out if c['t'] == 'town'),
        os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
