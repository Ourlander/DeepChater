# -*- coding: utf-8 -*-
"""导出一级地图的道路（陆路 + 海路）。"""
import io
import json
import math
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

    def dist(a, b):
        dy = (b['lat'] - a['lat']) * 111.32
        dx = (b['lon'] - a['lon']) * 111.32 * math.cos(math.radians((a['lat'] + b['lat']) / 2))
        return math.hypot(dx, dy)

    # 现有网络的边
    have = set()
    for r in roads:
        if r['from_id'] in locs and r['to_id'] in locs:
            have.add(tuple(sorted([r['from_id'], r['to_id']])))

    # 路网加密：每个地点连到最近的 3 个尚未连通的地点（艺术化补全，不是史料）
    ls = list(locs.values())
    auto = []
    for a in ls:
        cand = sorted((dist(a, c), c) for c in ls if c['id'] != a['id'])[:6]
        added = 0
        for _, c in cand:
            key = tuple(sorted([a['id'], c['id']]))
            if key in have:
                continue
            have.add(key)
            auto.append(dict(id='road_auto_%s_%s' % (a['id'], c['id']),
                             from_id=a['id'], to_id=c['id'], mode='land',
                             km=round(dist(a, c), 1), cls='sec'))
            added += 1
            if added >= 3:
                break

    out = []
    for r in roads:
        a, b = locs.get(r['from_id']), locs.get(r['to_id'])
        if not a or not b:
            continue
        pts = [[round(a['lon'], 4), round(a['lat'], 4)]]
        for w in (r.get('waypoints') or []):
            pts.append([round(w[0], 4), round(w[1], 4)])
        pts.append([round(b['lon'], 4), round(b['lat'], 4)])
        out.append(dict(id=r['id'], m=r['mode'], km=round(r.get('km', 0), 1), pts=pts, cls='main'))

    for r in auto:
        a, b = locs[r['from_id']], locs[r['to_id']]
        out.append(dict(id=r['id'], m='land', km=r['km'], cls='sec',
                        pts=[[round(a['lon'], 4), round(a['lat'], 4)],
                             [round(b['lon'], 4), round(b['lat'], 4)]]))

    out.sort(key=lambda x: x['id'])
    doc = dict(note='一级道路：陆路 172 条、海路 31 条', roads=out)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_roads.py 生成，勿手改\nwindow.L1_ROADS = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('道路 %d 条（陆 %d / 海 %d，其中自动补 %d），%.0f KB'
          % (len(out), sum(1 for r in out if r['m'] == 'land'),
             sum(1 for r in out if r['m'] == 'sea'), len(auto),
             os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
