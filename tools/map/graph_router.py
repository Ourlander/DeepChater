# -*- coding: utf-8 -*-
"""运行时寻路：路网图 + 端点短 A*。

像素级 A* 平均 0.77 s/请求，不能放主线程。改为：
  1. 长途：在「地点—道路」图上跑 Dijkstra（权重 = 里程 / 该地形速度），毫秒级
  2. 端点：单位所在野外位置 → 最近地点，用短距离 A*（窗口 60 格）
  3. 结果缓存

接口：
    r = Router()
    route = r.route((lon,lat), (lon,lat))   # [(lon,lat), ...]
"""
import heapq
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathfind import PathFinder  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(T, 'data')

SPEED = {'plain': 32.0, 'coast': 28.0, 'hill': 26.0, 'mountain': 18.0,
         'marsh': 14.0, 'sea': 85.0}


def km(a, b):
    dy = (b[1] - a[1]) * 111.32
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


class Router:
    def __init__(self, terrain_dir=None):
        with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
            self.locs = json.load(f)
        self.by_id = {l['id']: l for l in self.locs}
        with io.open(os.path.join(DATA, 'roads.json'), encoding='utf-8') as f:
            roads = json.load(f)

        self.adj = {}
        for r in roads:
            a, b = r['from_id'], r['to_id']
            if a not in self.by_id or b not in self.by_id:
                continue
            speed = SPEED.get(r.get('terrain'), 26.0)
            w = r.get('days') or max(0.2, r['km'] / speed)
            self.adj.setdefault(a, []).append((b, w))
            self.adj.setdefault(b, []).append((a, w))

        self.pf = PathFinder(terrain_dir) if terrain_dir else PathFinder()
        self.cache = {}
        self.stats = dict(graph=0, short=0, cached=0)

    def nearest(self, lon, lat):
        best = None
        for l in self.locs:
            d = km((lon, lat), (l['lon'], l['lat']))
            if best is None or d < best[0]:
                best = (d, l)
        return best[1], best[0]

    def _graph_route(self, a_id, b_id):
        dist = {a_id: 0.0}
        came = {}
        heap = [(0.0, a_id)]
        while heap:
            d, u = heapq.heappop(heap)
            if u == b_id:
                break
            if d > dist.get(u, 1e18):
                continue
            for v, w in self.adj.get(u, []):
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    came[v] = u
                    heapq.heappush(heap, (nd, v))
        if b_id not in dist:
            return None
        seq = [b_id]
        while seq[-1] in came:
            seq.append(came[seq[-1]])
        seq.reverse()
        return [self.by_id[i] for i in seq]

    def route(self, start, goal):
        key = (round(start[0], 3), round(start[1], 3), round(goal[0], 3), round(goal[1], 3))
        if key in self.cache:
            self.stats['cached'] += 1
            return self.cache[key]

        a, da = self.nearest(*start)
        b, db = self.nearest(*goal)
        pts = []

        # 出发段：野外 -> 最近地点（短 A*）
        if da > 0.8:
            head = self.pf.route(start, (a['lon'], a['lat']))
            if head:
                pts.extend(head[:-1])
                self.stats['short'] += 1
        pts.append((a['lon'], a['lat']))

        if a['id'] != b['id']:
            seq = self._graph_route(a['id'], b['id'])
            if seq:
                self.stats['graph'] += 1
                pts.extend([(l['lon'], l['lat']) for l in seq[1:-1]])

        pts.append((b['lon'], b['lat']))
        if db > 0.8:
            tail = self.pf.route((b['lon'], b['lat']), goal)
            if tail:
                pts.extend(tail[1:])
                self.stats['short'] += 1

        # 去重相邻重复点
        out = []
        for p in pts:
            if not out or km(out[-1], p) > 0.05:
                out.append((round(p[0], 5), round(p[1], 5)))
        self.cache[key] = out
        return out

    def route_km(self, pts):
        return sum(km(a, b) for a, b in zip(pts, pts[1:]))
