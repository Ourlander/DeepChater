# -*- coding: utf-8 -*-
"""导出二级地图的矢量叠加数据（边界、道路、聚落点）。

位图放大就糊。这里把边界与道路做成折线、聚落做成点，
审查器在 canvas 上画，任何缩放都清晰；地形仍用位图当底纹。

产出 docs/大地图/审查器/l2_vectors.js
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l2_vectors.js')


def main():
    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(T, 'data', 'roads.json'), encoding='utf-8') as f:
        roads = json.load(f)
    with io.open(os.path.join(T, 'data', 'provinces.json'), encoding='utf-8') as f:
        provinces = {p['id']: p for p in json.load(f)}
    with io.open(os.path.join(T, 'data', 'polities.json'), encoding='utf-8') as f:
        polities = {p['id']: p for p in json.load(f)}
    with io.open(os.path.join(T, 'terrain', 'borders.json'), encoding='utf-8') as f:
        borders = json.load(f)

    # 地形路径（A* 结果）优先，没有则用两点直线
    rp_path = os.path.join(T, 'terrain', 'road_paths.json')
    paths = {}
    if os.path.exists(rp_path):
        with io.open(rp_path, encoding='utf-8') as f:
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
        dedup = []
        for p in pts:
            if not dedup or abs(p[0] - dedup[-1][0]) + abs(p[1] - dedup[-1][1]) > 1e-6:
                dedup.append([round(p[0], 5), round(p[1], 5)])
        road_out.append(dict(id=r['id'], cls=r.get('class', 'secondary'), pts=dedup))

    settle_out = []
    for l in locs:
        mn = l.get('map_norm')
        if not mn:
            continue
        p = provinces.get(l.get('province_id'), {})
        settle_out.append(dict(
            id=l['id'], n=l['name_zh'], t=l['type'],
            x=round(mn[0], 5), y=round(mn[1], 5),
            prov=p.get('id'), pol=p.get('polity_id'),
            lod=l.get('lod_min_zoom', 2.0),
        ))

    # 政体配色（与 2D 图一致，来自 build_toscana_map 的 POLITY_COLOR）
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)
    pol_colors = {k: list(v) for k, v in btm.POLITY_COLOR.items()}

    # 边界段去重：borders.json 里同一段可能出现两次（两侧各一次），
    # 直接画会让线看起来又粗又实。
    def dedupe(segs):
        seen = set()
        out = []
        for s in segs:
            a = tuple(round(v, 5) for v in s[0])
            b = tuple(round(v, 5) for v in s[1])
            key = (min(a, b), max(a, b))
            if key in seen:
                continue
            seen.add(key)
            out.append([list(a), list(b)])
        return out

    polity_segs = [item.get('seg', item) for item in borders.get('polity', [])]
    province_segs = [item.get('seg', item) if isinstance(item, dict) else item
                     for item in borders.get('province', [])]
    polity_segs = dedupe(polity_segs)
    province_segs = dedupe(province_segs)

    # 行省：用其下辖地点的重心当标签位置
    prov_acc = {}
    for l in locs:
        pid = l.get('province_id')
        mn = l.get('map_norm')
        if not pid or not mn:
            continue
        a = prov_acc.setdefault(pid, [0.0, 0.0, 0])
        a[0] += mn[0]
        a[1] += mn[1]
        a[2] += 1
    # 行省标签落在“治所”而不是几何重心：重心常落在省界边上
    TIER = {'capital': 0, 'city': 1, 'town': 2, 'port': 3}
    seat = {}
    for l in locs:
        pid = l.get('province_id')
        mn = l.get('map_norm')
        if not pid or not mn:
            continue
        cur = seat.get(pid)
        rank = TIER.get(l['type'], 9)
        if cur is None or rank < cur[0]:
            seat[pid] = (rank, mn[0], mn[1], l['name_zh'])
    province_out = []
    for p in provinces.values():
        a = prov_acc.get(p['id'])
        s0 = seat.get(p['id'])
        if s0:
            x, y = s0[1], s0[2]
        elif a and a[2]:
            x, y = a[0] / a[2], a[1] / a[2]
        else:
            continue
        province_out.append(dict(
            id=p['id'], n=p.get('name_zh', p['id']), pol=p.get('polity_id'),
            x=round(x, 5), y=round(y, 5),
            seat=s0[3] if s0 else None,
        ))
    province_out.sort(key=lambda x: -x['n'].__len__())

    pol_names = {p['id']: p.get('name_zh', p['id']) for p in polities.values()}

    doc = dict(
        polity_color=pol_colors,
        polity_names=pol_names,
        provinces=province_out,
        note='二级地图矢量叠加：坐标系与 2400×1600 的底图一致（map_norm，y 向下）',
        size=[2400, 1600],
        polity=polity_segs,
        province=province_segs,
        roads=road_out,
        settlements=settle_out,
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_viewer_l2.py 生成，勿手改\nwindow.L2_VECTORS = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('已输出 l2_vectors.js：边界 %d/%d 段，道路 %d 条，聚落 %d 个，%.0f KB'
          % (len(doc['polity']), len(doc['province']), len(road_out), len(settle_out),
             os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
