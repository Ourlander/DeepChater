# -*- coding: utf-8 -*-
"""寻路性能基准：100 个请求的耗时、最慢请求、缓存命中。

用法：python tools/map/bench_pathfind.py [requests]
"""
import io
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from pathfind import PathFinder  # noqa: E402

TERRAIN = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    with io.open(os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data', 'locations.json'),
                 encoding='utf-8') as f:
        locs = json.load(f)

    rng = random.Random(20261207)
    pairs = []
    for _ in range(n):
        a, c = rng.sample(locs, 2)
        pairs.append(((a['lon'], a['lat']), (c['lon'], c['lat'])))

    t0 = time.time()
    pf = PathFinder()
    init = time.time() - t0

    times = []
    km = []
    fails = 0
    for a, c in pairs:
        t = time.time()
        r = pf.route(a, c)
        dt = time.time() - t
        times.append(dt)
        if r:
            km.append(pf.route_km(r))
        else:
            fails += 1

    times_sorted = sorted(times)
    total = sum(times)
    print('请求数 %d，初始化 %.2fs' % (n, init))
    print('总耗时 %.1fs，平均 %.2fs，中位 %.2fs' % (
        total, total / n, times_sorted[len(times_sorted) // 2]))
    print('最快 %.3fs，最慢 %.2fs（第 95 百分位 %.2fs）' % (
        times_sorted[0], times_sorted[-1], times_sorted[int(n * 0.95) - 1]))
    print('失败 %d 条，平均里程 %.1f km' % (fails, sum(km) / max(1, len(km))))

    # 缓存：重复同样的 20 个请求
    t = time.time()
    hits = 0
    for a, c in pairs[:20]:
        before = pf.cache_hit
        pf.route(a, c)
        if pf.cache_hit > before:
            hits += 1
    print('重复 20 个请求耗时 %.3fs（缓存命中 %d/20）' % (time.time() - t, hits))
    print('缓存统计：命中 %d，未命中 %d' % (pf.cache_hit, pf.cache_miss))
    return 0


if __name__ == '__main__':
    sys.exit(main())
