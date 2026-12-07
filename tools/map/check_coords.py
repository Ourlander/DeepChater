# -*- coding: utf-8 -*-
"""交叉校验同一地点的三套坐标是否自洽。

  1. 数据里的经纬度
  2. 2D 图的 map_norm（LCC 投影，0–1）
  3. 3D 场景的 placement.json（墨卡托换算后的世界坐标）

任何一套错位，这里都会报出来。

用法：python tools/map/check_coords.py
"""
import importlib.util
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(T, 'data')
CAMP = os.path.join(T, 'campaign')


def load(path):
    with io.open(path, encoding='utf-8') as f:
        return json.load(f)


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def main():
    locs = load(os.path.join(DATA, 'locations.json'))
    meta = load(os.path.join(T, 'terrain', 'heightmap_meta.json'))
    place = load(os.path.join(CAMP, 'placement.json'))
    b = meta['bounds']
    W = place['world_width']
    D = place['world_depth']
    by = {s['id']: s for s in place['settlements']}

    # 用 2D 生成器的 LCC 实现，保证校验的是同一套公式
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)

    errors = []
    warn = []
    max_xy = 0.0
    max_norm = 0.0
    mn, ms = merc(b['north']), merc(b['south'])

    for l in locs:
        s = by.get(l['id'])
        if not s:
            errors.append('%s 没有摆放记录' % l['id'])
            continue

        # 3D：墨卡托 → 世界坐标
        nx = (l['lon'] - b['west']) / (b['east'] - b['west'])
        ny = (mn - merc(l['lat'])) / (mn - ms)
        ex = (nx - 0.5) * W
        ey = (0.5 - ny) * D
        d = math.hypot(ex - s['x'], ey - s['y'])
        max_xy = max(max_xy, d)
        if d > 0.5:
            errors.append('%s 的 3D 坐标偏差 %.2f 单位（期望 %.2f,%.2f 实际 %.2f,%.2f）'
                          % (l['id'], d, ex, ey, s['x'], s['y']))

        # 2D：LCC → map_norm
        if 'map_norm' in l:
            mx, my = btm.to_norm(l['lon'], l['lat'])
            dn = max(abs(mx - l['map_norm'][0]), abs(my - l['map_norm'][1]))
            max_norm = max(max_norm, dn)
            if dn > 1e-4:
                errors.append('%s 的 map_norm 与投影不符（差 %.5f）' % (l['id'], dn))
            if not (0 <= l['map_norm'][0] <= 1 and 0 <= l['map_norm'][1] <= 1):
                errors.append('%s 的 map_norm 超出 0–1' % l['id'])
        else:
            warn.append('%s 没有 map_norm' % l['id'])

    # 城门坐标应落在聚落附近（半径 6 单位内）
    for s in place['settlements']:
        g = s.get('gate')
        if not g:
            continue
        dg = math.hypot(g[0] - s['x'], g[1] - s['y'])
        if dg > 6.0:
            errors.append('%s 的城门距聚落中心 %.1f 单位，太远' % (s['id'], dg))

    print('地点 %d，摆放 %d' % (len(locs), len(place['settlements'])))
    print('3D 坐标最大偏差 %.4f 单位；map_norm 最大偏差 %.2e' % (max_xy, max_norm))
    gates = [s for s in place['settlements'] if s.get('gate')]
    print('有城门坐标的聚落 %d' % len(gates))

    if warn:
        print('警告 %d 条' % len(warn))
        for w in warn[:5]:
            print('  !', w)
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors[:10]:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
