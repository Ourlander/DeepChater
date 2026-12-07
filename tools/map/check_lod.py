# -*- coding: utf-8 -*-
"""校验分层显示（LOD）是否按缩放在合适的层级出现。

做两件事：
  1. 数据检查：每个地点的 lod_min_zoom 是否合理，各类型是否在自己的区间出现
  2. 渲染检查：按 zoom 0 / 1 / 1.5 / 2 / 3 各渲染一张，人工可看图

用法：python tools/map/check_lod.py
"""
import importlib.util
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(T, 'data')
ART = os.path.join(T, 'art')
OUT = os.path.join(ART, 'lod_check')

ZOOMS = [0.0, 1.0, 1.5, 2.0, 3.0]
# lod_min_zoom 带 ±0.12 的确定性抖动（避免同帧批量出现），
# 且同一类型可能按重要性落在相邻档，所以区间留出余量。
EXPECT = {
    'capital': (0.0, 0.2),
    'city': (0.0, 1.6),
    'town': (0.7, 2.1),
    'castle': (0.7, 2.1),
    'port': (0.7, 2.1),
    'village': (1.7, 2.4),
}


def load(name):
    with io.open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def main():
    locs = load('locations.json')
    roads = load('roads.json')
    errors = []
    warn = []

    missing = [l['id'] for l in locs if 'lod_min_zoom' not in l]
    if missing:
        errors.append('%d 个地点缺 lod_min_zoom，例：%s' % (len(missing), missing[:3]))

    print('按 zoom 统计可见数量')
    print('%-6s %-7s %-6s %-6s %-6s %-7s %-7s' %
          ('zoom', '首府', '城市', '城镇', '城堡', '港口', '村庄'))
    prev = None
    for z in ZOOMS:
        vis = [l for l in locs if l.get('lod_min_zoom', 0) <= z]
        cnt = {k: sum(1 for l in vis if l['type'] == k) for k in EXPECT}
        total = len(vis)
        print('%-6.1f %-7d %-6d %-6d %-6d %-7d %-7d'
              % (z, cnt['capital'], cnt['city'], cnt['town'],
                 cnt['castle'], cnt['port'], cnt['village']))
        if prev is not None and total < prev:
            errors.append('zoom %.1f 的可见数(%d)少于更低一级(%d)' % (z, total, prev))
        prev = total

    # 类型出现区间
    for kind, (lo, hi) in EXPECT.items():
        ks = [l['lod_min_zoom'] for l in locs if l['type'] == kind]
        if not ks:
            warn.append('没有 %s 类型' % kind)
            continue
        kmin, kmax = min(ks), max(ks)
        if kmin < lo - 1e-6 or kmax > hi + 1e-6:
            errors.append('%s 的 lod_min_zoom 超出预期区间 [%.1f, %.1f]：实际 %.2f–%.2f'
                          % (kind, lo, hi, kmin, kmax))

    # 全部类型在最高 zoom 都要可见
    for kind in EXPECT:
        if not any(l['type'] == kind and l.get('lod_min_zoom', 9) <= 3.0 for l in locs):
            if any(l['type'] == kind for l in locs):
                errors.append('%s 在 zoom 3 仍不可见' % kind)

    # 道路
    road_missing = [r['id'] for r in roads if 'lod_min_zoom' not in r]
    if road_missing:
        errors.append('%d 条道路缺 lod_min_zoom' % len(road_missing))
    for z in (0.0, 1.5, 3.0):
        n = sum(1 for r in roads if r.get('lod_min_zoom', 0) <= z)
        print('zoom %.1f 可见道路 %d / %d' % (z, n, len(roads)))

    # 渲染五档（--no-render 时跳过，供 verify_all 快速调用）
    if '--no-render' not in sys.argv:
        spec = importlib.util.spec_from_file_location(
            'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
        btm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(btm)
        data = btm.write_json()
        os.makedirs(OUT, exist_ok=True)
        for z in ZOOMS:
            out = os.path.join(OUT, 'zoom_%s.png' % str(z).replace('.', '_'))
            btm.render(*data, out, mode='province',
                       title='分层校验 · zoom %.1f' % z, lod=z)
            print('已渲染', os.path.relpath(out, ROOT))

    print()
    if warn:
        print('警告 %d 条：' % len(warn))
        for w in warn:
            print('  !', w)
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
