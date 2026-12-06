# -*- coding: utf-8 -*-
"""地图数据一致性检查。

用法：python tools/map/check_map_data.py
退出码：0 = 通过（可能有警告）；1 = 有错误。
只读，不改数据。
"""
import json
import io
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def load(name):
    with io.open(os.path.join(DATA, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def main():
    try:
        meta = load('map_meta')
    except FileNotFoundError:
        meta = load('meta')
    locations = load('locations')
    polities = load('polities')
    roads = load('roads')
    try:
        regions = load('regions')
    except FileNotFoundError:
        # 区域级地图（如托斯卡纳）可能没有 regions.json，用地点上的 region_id 推断
        regions = [dict(id=r) for r in sorted({l.get('region_id') for l in locations if l.get('region_id')})]

    bounds = meta.get('bounds') or {}
    west, east = bounds.get('west'), bounds.get('east')
    south, north = bounds.get('south'), bounds.get('north')

    # ---------- ID 唯一性 ----------
    for label, items in (('region', regions), ('polity', polities),
                         ('location', locations), ('road', roads)):
        seen = set()
        for it in items:
            i = it.get('id', '')
            if not i:
                err('%s 有空 id：%r' % (label, it))
            elif i in seen:
                err('%s id 重复：%s' % (label, i))
            seen.add(i)

    region_ids = {r['id'] for r in regions}
    polity_ids = {p['id'] for p in polities}
    loc_ids = {l['id'] for l in locations}

    # ---------- 引用完整性 ----------
    for r in regions:
        p = r.get('parent_id')
        if p and p not in region_ids:
            err('region %s 的 parent_id 不存在：%s' % (r['id'], p))

    for p in polities:
        cap = p.get('capital_id')
        if cap and cap not in loc_ids:
            err('polity %s 的 capital_id 不存在：%s' % (p['id'], cap))

    for l in locations:
        if l.get('polity_id') and l['polity_id'] not in polity_ids:
            err('location %s 的 polity_id 不存在：%s' % (l['id'], l['polity_id']))
        if l.get('region_id') and l['region_id'] not in region_ids:
            err('location %s 的 region_id 不存在：%s' % (l['id'], l['region_id']))

    # ---------- 坐标 ----------
    coord_seen = {}
    for l in locations:
        lon, lat = l.get('lon'), l.get('lat')
        if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
            err('location %s 坐标非数字' % l['id'])
            continue
        if not (-180 <= lon <= 180) or not (-90 <= lat <= 90):
            err('location %s 坐标越界：%s,%s' % (l['id'], lon, lat))
        if west is not None and not (west <= lon <= east and south <= lat <= north):
            warn('location %s 在图表边界外：%s,%s' % (l['id'], lon, lat))
        key = (round(lon, 4), round(lat, 4))
        if key in coord_seen:
            warn('坐标重复：%s 与 %s 都在 %s' % (coord_seen[key], l['id'], key))
        coord_seen[key] = l['id']

        mn = l.get('map_norm')
        if isinstance(mn, list) and len(mn) == 2:
            if not (0.0 <= mn[0] <= 1.0 and 0.0 <= mn[1] <= 1.0):
                err('location %s 的 map_norm 超出 0..1：%s' % (l['id'], mn))
        # tier / type / confidence 非空
        for field in ('name_zh', 'type', 'tier', 'confidence'):
            if not str(l.get(field, '')).strip():
                warn('location %s 缺字段 %s' % (l['id'], field))

    # ---------- 道路 ----------
    edge_seen = {}
    degree = {i: 0 for i in loc_ids}
    for r in roads:
        a, b = r.get('from_id'), r.get('to_id')
        if a not in loc_ids:
            err('road %s 的 from_id 不存在：%s' % (r['id'], a))
        if b not in loc_ids:
            err('road %s 的 to_id 不存在：%s' % (r['id'], b))
        if a == b:
            err('road %s 两端相同：%s' % (r['id'], a))
        if a in degree:
            degree[a] += 1
        if b in degree:
            degree[b] += 1

        key = tuple(sorted((str(a), str(b)))) + (r.get('mode'),)
        if key in edge_seen:
            err('道路重复：%s 与 %s 连接同样的 %s（模式 %s）'
                % (edge_seen[key], r['id'], (a, b), r.get('mode')))
        edge_seen[key] = r['id']

        km, days = r.get('km'), r.get('days')
        if not isinstance(km, (int, float)) or km <= 0:
            err('road %s 的 km 非法：%s' % (r['id'], km))
        if not isinstance(days, (int, float)) or days <= 0:
            err('road %s 的 days 非法：%s' % (r['id'], days))
        if r.get('danger') not in (1, 2, 3):
            warn('road %s 的 danger 不在 1..3：%s' % (r['id'], r.get('danger')))
        if r.get('mode') not in ('land', 'sea'):
            err('road %s 的 mode 非法：%s' % (r['id'], r.get('mode')))

        wps = r.get('waypoints', [])
        if not isinstance(wps, list):
            err('road %s 的 waypoints 不是数组' % r['id'])
            continue
        for w in wps:
            if not (isinstance(w, list) and len(w) == 2):
                err('road %s 的 waypoint 格式错误：%r' % (r['id'], w))
                continue
            lon, lat = w
            if not (isinstance(lon, (int, float)) and isinstance(lat, (int, float))):
                err('road %s 的 waypoint 坐标非数字' % r['id'])
            elif not (-180 <= lon <= 180 and -90 <= lat <= 90):
                err('road %s 的 waypoint 越界：%s' % (r['id'], w))
        if wps and r.get('mode') != 'sea':
            warn('road %s 是陆路却带 waypoints' % r['id'])

    # ---------- 连通性 ----------
    isolated = [i for i, d in degree.items() if d == 0]
    for i in isolated:
        err('location 无任何道路连接：%s' % i)

    # 全图连通分量（无向）
    adj = {i: set() for i in loc_ids}
    for r in roads:
        if r.get('from_id') in adj and r.get('to_id') in adj:
            adj[r['from_id']].add(r['to_id'])
            adj[r['to_id']].add(r['from_id'])
    seen = set()
    comps = []
    for start in adj:
        if start in seen:
            continue
        stack = [start]
        comp = []
        seen.add(start)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        comps.append(comp)
    if len(comps) > 1:
        big = sorted(comps, key=len, reverse=True)
        for c in big[1:]:
            err('存在不连通的小岛（%d 个地点）：%s' % (len(c), ', '.join(c[:6])))

    # ---------- 汇总 ----------
    print('地点 %d / 道路 %d / 政体 %d / 区域 %d' % (len(locations), len(roads), len(polities), len(regions)))
    sea = sum(1 for r in roads if r.get('mode') == 'sea')
    print('海路 %d（带航点 %d）' % (sea, sum(1 for r in roads if r.get('mode') == 'sea' and r.get('waypoints'))))
    print('\n错误 %d 条：' % len(errors))
    for e in errors:
        print('  ✗', e)
    if warnings:
        print('\n警告 %d 条：' % len(warnings))
        for w in warnings[:30]:
            print('  !', w)
        if len(warnings) > 30:
            print('  ... 其余 %d 条省略' % (len(warnings) - 30))
    return 1 if errors else 0


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        DATA = os.path.abspath(sys.argv[1])
    sys.exit(main())
