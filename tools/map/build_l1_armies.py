# -*- coding: utf-8 -*-
"""全欧演示军队：几支队伍沿全欧路网行军，供地图上的 counter 演示。

路线只用「欧洲路网图」做 Dijkstra（不碰 DEM，DEM 只有托斯卡纳范围）。
这是视觉演示，不是正式兵棋数据。

产出 docs/大地图/审查器/l1_armies.js
"""
import heapq
import io
import json
import math
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_armies.js')

ARMIES = [
    ('army_fi', 'infantry', 420, '#c0392b', 'loc_florence', 'loc_naples', 32.0),
    ('army_fr', 'cavalry', 260, '#2f6fb0', 'loc_paris', 'loc_milan', 48.0),
    ('army_at', 'ranged', 310, '#b8860b', 'loc_vienna', 'loc_venice', 30.0),
    ('army_en', 'infantry', 180, '#3f8f4f', 'loc_london', 'loc_paris', 32.0),
]


def km(a, b):
    dy = (b[1] - a[1]) * 111.32
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}
    with io.open(os.path.join(DATA, 'roads.json'), encoding='utf-8') as f:
        roads = json.load(f)

    adj = {}
    for r in roads:
        a, b = r['from_id'], r['to_id']
        if a not in locs or b not in locs:
            continue
        w = max(1.0, r.get('km', 100.0))
        adj.setdefault(a, []).append((b, w))
        adj.setdefault(b, []).append((a, w))

    def dijkstra(s, t):
        dist = {s: 0.0}
        came = {}
        h = [(0.0, s)]
        while h:
            d, u = heapq.heappop(h)
            if u == t:
                break
            if d > dist.get(u, 1e18):
                continue
            for v, w in adj.get(u, []):
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    came[v] = u
                    heapq.heappush(h, (nd, v))
        if t not in dist:
            return None
        seq = [t]
        while seq[-1] in came:
            seq.append(came[seq[-1]])
        seq.reverse()
        return seq

    out = []
    for aid, kind, strength, color, a_id, b_id, kmh in ARMIES:
        seq = dijkstra(a_id, b_id)
        if not seq:
            print('跳过（路网不连通）', aid)
            continue
        route = [(locs[i]['lon'], locs[i]['lat']) for i in seq]
        total = sum(km(p, q) for p, q in zip(route, route[1:]))
        step = kmh / 24.0
        pos = list(route[0])
        idx = 1
        done = 0.0
        samples = [dict(t=0, lon=round(pos[0], 4), lat=round(pos[1], 4), km=0)]
        h = 0
        while idx < len(route) and h < 900:
            h += 1
            budget = step
            while budget > 1e-9 and idx < len(route):
                nxt = route[idx]
                d = km(pos, nxt)
                if d <= budget:
                    pos = list(nxt)
                    idx += 1
                    done += d
                    budget -= d
                else:
                    k = budget / d
                    pos = [pos[0] + (nxt[0] - pos[0]) * k, pos[1] + (nxt[1] - pos[1]) * k]
                    done += budget
                    budget = 0
            samples.append(dict(t=h, lon=round(pos[0], 4), lat=round(pos[1], 4),
                                km=round(done, 1)))
        out.append(dict(id=aid, kind=kind, strength=strength, color=color,
                        total=round(total, 1), hours=samples[-1]['t'], samples=samples))

    doc = dict(note='全欧军队演示：路网 Dijkstra + 固定速度逐小时采样；不是正式兵棋数据',
               armies=out)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_armies.py 生成，勿手改\nwindow.L1_ARMIES = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    for a in out:
        print('%-10s %-9s %6.1f km  %3d h' % (a['id'], a['kind'], a['total'], a['hours']))
    print('%.0f KB' % (os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
