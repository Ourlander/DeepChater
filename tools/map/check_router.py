# -*- coding: utf-8 -*-
"""校验运行时寻路（路网图 + 短 A*）的输出是否可用。

检查：起终点贴合（误差 < 0.8 km）、相邻点间距不出现离谱跳跃、重复调用结果一致。
用法：python tools/map/check_router.py
"""
import io
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from graph_router import Router, km  # noqa: E402


def main():
    r = Router()
    with io.open(os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data', 'locations.json'),
                 encoding='utf-8') as f:
        locs = json.load(f)
    rng = random.Random(11)
    pairs = [rng.sample(locs, 2) for _ in range(20)]

    errors = []
    for a, b in pairs:
        s, g = (a['lon'], a['lat']), (b['lon'], b['lat'])
        route = r.route(s, g)
        if not route:
            errors.append('%s→%s 无路线' % (a['id'], b['id']))
            continue
        if km(route[0], s) > 0.8:
            errors.append('%s 起点偏离 %.2f km' % (a['id'], km(route[0], s)))
        if km(route[-1], g) > 0.8:
            errors.append('%s 终点偏离 %.2f km' % (a['id'], km(route[-1], g)))
        for p, q in zip(route, route[1:]):
            if km(p, q) > 120:   # 单条道路边长可能很长（如 90 km 的干线）
                errors.append('%s 路径出现 %.1f km 的空跳' % (a['id'], km(p, q)))
                break
        again = r.route(s, g)
        if again != route:
            errors.append('%s 重复调用结果不一致' % a['id'])

    print('检查 %d 条路线，缓存命中 %d' % (len(pairs), r.stats['cached']))
    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors[:8]:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
