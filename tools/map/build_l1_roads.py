# -*- coding: utf-8 -*-
"""导出一级地图的道路（陆路 + 海路）。"""
import io
import json
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_roads.js')


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}
    with io.open(os.path.join(DATA, 'roads.json'), encoding='utf-8') as f:
        roads = json.load(f)

    out = []
    for r in roads:
        a, b = locs.get(r['from_id']), locs.get(r['to_id'])
        if not a or not b:
            continue
        pts = [[round(a['lon'], 4), round(a['lat'], 4)]]
        for w in (r.get('waypoints') or []):
            pts.append([round(w[0], 4), round(w[1], 4)])
        pts.append([round(b['lon'], 4), round(b['lat'], 4)])
        out.append(dict(id=r['id'], m=r['mode'], km=round(r.get('km', 0), 1), pts=pts))

    out.sort(key=lambda x: x['id'])
    doc = dict(note='一级道路：陆路 172 条、海路 31 条', roads=out)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_roads.py 生成，勿手改\nwindow.L1_ROADS = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('道路 %d 条（陆 %d / 海 %d），%.0f KB'
          % (len(out), sum(1 for r in out if r['m'] == 'land'),
             sum(1 for r in out if r['m'] == 'sea'),
             os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
