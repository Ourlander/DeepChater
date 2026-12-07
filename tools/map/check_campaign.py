# -*- coding: utf-8 -*-
"""校验三级地图的 3D 产物是否齐全、是否与数据对得上。

用法：python tools/map/check_campaign.py
只读，不改文件。
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(T, 'data')
TERRAIN = os.path.join(T, 'terrain')
CAMP = os.path.join(T, 'campaign')

errors = []
warn = []


def load(path):
    with io.open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    locs = load(os.path.join(DATA, 'locations.json'))
    by_id = {l['id']: l for l in locs}
    meta = load(os.path.join(TERRAIN, 'heightmap_meta.json'))
    place_path = os.path.join(CAMP, 'placement.json')
    if not os.path.exists(place_path):
        print('✗ 缺少 placement.json，先跑 build_campaign_scene.py')
        return 1
    place = load(place_path)

    # 地形网格与贴图
    for name in ('terrain.fbx', 'terrain_low.fbx'):
        p = os.path.join(CAMP, name)
        if not os.path.exists(p):
            errors.append('缺少 %s' % name)
    hi = os.path.join(CAMP, 'terrain.fbx')
    lo = os.path.join(CAMP, 'terrain_low.fbx')
    if os.path.exists(hi) and os.path.exists(lo):
        if os.path.getsize(lo) >= os.path.getsize(hi):
            errors.append('terrain_low.fbx 不比 terrain.fbx 小，LOD 没生效')

    for name in ('splat.png', 'detail_grass.png', 'detail_rock.png',
                 'detail_dirt.png', 'detail_sand.png', 'terrain_color.png',
                 'heightmap.png', 'borders.json'):
        if not os.path.exists(os.path.join(TERRAIN, name)):
            errors.append('缺少 terrain/%s' % name)

    sp = os.path.join(TERRAIN, 'splat.png')
    if os.path.exists(sp):
        im = Image.open(sp)
        if im.mode != 'RGBA':
            errors.append('splat.png 不是 RGBA')
        if im.size[0] < 512:
            warn.append('splat.png 分辨率偏低：%s' % (im.size,))

    # 摆放数据
    settlements = place.get('settlements', [])
    print('摆放记录 %d 条，地点 %d 个' % (len(settlements), len(locs)))
    if len(settlements) != len(locs):
        errors.append('摆放数与地点数不一致：%d vs %d' % (len(settlements), len(locs)))

    ids_place = {s['id'] for s in settlements}
    missing = sorted(set(by_id) - ids_place)
    extra = sorted(ids_place - set(by_id))
    if missing:
        errors.append('这些地点没有摆放记录：%s' % ', '.join(missing[:5]))
    if extra:
        errors.append('摆放里有不存在的地点：%s' % ', '.join(extra[:5]))

    W = place.get('world_width', 0)
    D = place.get('world_depth', 0)
    if abs(W - 250.0) > 1e-6:
        warn.append('世界宽度不是 250：%s' % W)

    # 坐标范围
    bad_pos = [s['id'] for s in settlements
               if not (-W / 2 - 1 <= s['x'] <= W / 2 + 1 and -D / 2 - 1 <= s['y'] <= D / 2 + 1)]
    if bad_pos:
        errors.append('坐标越界：%s' % ', '.join(bad_pos[:5]))

    # 预制件存在性
    kinds = {s['kind'] for s in settlements}
    for kind in sorted(kinds):
        pats = [p for p in os.listdir(CAMP) if p.startswith('settle_%s_v' % kind) and p.endswith('.fbx')]
        if not pats:
            errors.append('缺少等级 %s 的预制件' % kind)
    print('聚落等级 %d 种，预制件 %d 个' % (len(kinds), len([p for p in os.listdir(CAMP) if p.startswith('settle_')])))

    # 高度是否与高程数据一致（抽样 10 个）
    try:
        hm = np.load(os.path.join(TERRAIN, 'heightmap.npy'))
        hh, hw = hm.shape
        import math

        def merc(deg):
            return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))

        b = meta['bounds']
        mn, ms = merc(b['north']), merc(b['south'])
        exag = place.get('height_exaggeration', 2.4)
        checked = 0
        for s in settlements[:10]:
            loc = by_id.get(s['id'])
            if not loc:
                continue
            nx = (loc['lon'] - b['west']) / (b['east'] - b['west'])
            ny = (mn - merc(loc['lat'])) / (mn - ms)
            i = int(round(nx * (hw - 1)))
            j = int(round(ny * (hh - 1)))
            z = max(0.0, float(hm[j, i])) / 1000.0 * exag
            if abs(z - s['z']) > 2.0:
                warn.append('%s 的 z(%.2f) 与高程推算(%.2f) 差得多' % (s['id'], s['z'], z))
            checked += 1
        print('抽样核对高度 %d 个' % checked)
    except FileNotFoundError:
        warn.append('没有 heightmap.npy，跳过高度核对')

    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
    if warn:
        print('警告 %d 条：' % len(warn))
        for w in warn[:10]:
            print('  !', w)
    if not errors:
        print('错误 0 条')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
