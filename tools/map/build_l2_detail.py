# -*- coding: utf-8 -*-
"""把托斯卡纳的细节数据导出成「经纬度」形式，供一级地图在放大时直接叠加。

目的：一级和二级合并成同一张连续地图——缩放时只增加细节，不换图。
产出 docs/大地图/审查器/l2_detail.js
"""
import io
import json
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l2_detail.js')


def dedupe(segs):
    seen, out = set(), []
    for s in segs:
        a = tuple(round(v, 5) for v in s[0])
        b = tuple(round(v, 5) for v in s[1])
        key = (min(a, b), max(a, b))
        if key in seen:
            continue
        seen.add(key)
        out.append([list(a), list(b)])
    return out


def main():
    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(T, 'data', 'roads.json'), encoding='utf-8') as f:
        roads = json.load(f)
    with io.open(os.path.join(T, 'terrain', 'borders.json'), encoding='utf-8') as f:
        borders = json.load(f)

    paths = {}
    rp = os.path.join(T, 'terrain', 'road_paths.json')
    if os.path.exists(rp):
        with io.open(rp, encoding='utf-8') as f:
            paths = json.load(f).get('roads', {})

    by_id = {l['id']: l for l in locs}
    road_out = []
    for r in roads:
        if r.get('mode') != 'land':
            continue
        a, b = by_id.get(r['from_id']), by_id.get(r['to_id'])
        if not a or not b:
            continue
        wps = (paths.get(r['id'], {}) or {}).get('waypoints') or []
        pts = [[a['lon'], a['lat']]] + [[p[0], p[1]] for p in wps] + [[b['lon'], b['lat']]]
        clean = []
        for p in pts:
            q = [round(p[0], 5), round(p[1], 5)]
            if not clean or q != clean[-1]:
                clean.append(q)
        road_out.append(dict(id=r['id'], pts=clean))

    places = []
    for l in locs:
        places.append(dict(
            id=l['id'], n=l['name_zh'], lon=round(l['lon'], 5), lat=round(l['lat'], 5),
            t=l['type'], pv=l.get('province_id'), pol=l.get('polity_id'),
        ))

    def as_seg(s):
        return s.get('seg', s) if isinstance(s, dict) else s

    prov = [as_seg(s) for s in borders.get('province', [])]
    polity = [as_seg(s) for s in borders.get('polity', [])]

    doc = dict(
        note='托斯卡纳细节（经纬度），供一级地图放大时连续叠加',
        places=places,
        roads=road_out,
        province=dedupe(prov),
        polity=dedupe(polity),
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l2_detail.py 生成，勿手改\nwindow.L2_DETAIL = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('地点 %d，道路 %d，省界 %d，政体界 %d，%.0f KB'
          % (len(places), len(road_out), len(doc['province']), len(doc['polity']),
             os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
