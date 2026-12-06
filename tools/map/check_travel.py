# -*- coding: utf-8 -*-
"""旅行时间合理性校验。

按道路的 days 跑最短路，与参考旅行时间对比。
参考值来自历史旅行速度的常识区间（步行/商队），标注为【参考】，
不是精确史料；这个脚本只判断"数量级是否离谱"。

用法：python tools/map/check_travel.py [数据目录]
"""
import heapq
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DEFAULT = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data')

# (起点, 终点, 参考天数下限, 上限, 说明)
PAIRS = [
    ('loc_fi_florence', 'loc_si_siena', 2, 3.5, '佛罗伦萨—锡耶纳，约 50 km'),
    ('loc_fi_florence', 'loc_pi_pisa', 2, 4, '佛罗伦萨—比萨，约 70 km'),
    ('loc_fi_florence', 'loc_lu_lucca', 1.5, 3, '佛罗伦萨—卢卡，约 60 km'),
    ('loc_fi_florence', 'loc_ar_arezzo', 2, 3.5, '佛罗伦萨—阿雷佐，约 60 km'),
    ('loc_si_siena', 'loc_si_grosseto', 2.5, 5, '锡耶纳—格罗塞托，约 75 km'),
    ('loc_fi_florence', 'loc_si_radicofani', 4, 7, '佛罗伦萨—拉迪科法尼，约 120 km'),
    ('loc_pi_pisa', 'loc_pb_piombino', 1, 3, '比萨—皮翁比奥，沿海约 90 km'),
]


def load(base, name):
    with io.open(os.path.join(base, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def dijkstra(nodes, roads, start):
    adj = {n: [] for n in nodes}
    for r in roads:
        a, b = r['from_id'], r['to_id']
        adj.setdefault(a, []).append((b, r['days'], r['km'], r['id']))
        adj.setdefault(b, []).append((a, r['days'], r['km'], r['id']))
    dist = {start: (0, 0.0)}
    prev = {}
    pq = [(0, 0.0, start)]
    while pq:
        d, km, cur = heapq.heappop(pq)
        if d > dist.get(cur, (1 << 30, 0))[0]:
            continue
        for (nxt, w, k, rid) in adj.get(cur, []):
            nd, nk = d + w, km + k
            if nxt not in dist or nd < dist[nxt][0]:
                dist[nxt] = (nd, nk)
                prev[nxt] = (cur, rid)
                heapq.heappush(pq, (nd, nk, nxt))
    return dist, prev


def main(base=None):
    base = base or DATA_DEFAULT
    nodes = {l['id']: l for l in load(base, 'locations')}
    roads = load(base, 'roads')

    failures = 0
    print('%-28s %6s %8s %10s  %s' % ('路线', '天数', '里程', '参考区间', '判定'))
    for (a, b, lo, hi, note) in PAIRS:
        if a not in nodes or b not in nodes:
            print('%-28s  地点缺失：%s / %s' % (note, a, b))
            failures += 1
            continue
        dist, _ = dijkstra(nodes, roads, a)
        if b not in dist:
            print('%-28s  不可达！' % note[:28])
            failures += 1
            continue
        days, km = dist[b]
        ok = lo <= days <= hi
        if not ok:
            failures += 1
        print('%-28s %6.1f %8.0f %10s  %s' % (
            note[:28], days, km, '%g–%g 天' % (lo, hi), 'OK' if ok else '**超出**'))

    print()
    if failures:
        print('有 %d 条超出参考区间——检查 km/day 参数或路线绕行。' % failures)
        return 1
    print('全部落在参考区间内。')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
