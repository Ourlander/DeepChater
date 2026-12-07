# -*- coding: utf-8 -*-
"""可复用的地形 A* 寻路。

用途：兵人、商队、信使等在**野外任意两点**之间找路，不需要沿着既有道路。
代价 = 1 + k×坡度（翻山更贵），返回经纬度折线（已简化）。

用法：
    from pathfind import PathFinder
    pf = PathFinder()
    route = pf.route([(11.25, 43.77), (11.05, 43.22)])   # 多点依次寻路
"""
import heapq
import io
import json
import math
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TERRAIN = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')

SLOPE_K = 6.0
SIMPLIFY_EVERY = 6


class PathFinder:
    def __init__(self, terrain_dir=TERRAIN, slope_k=SLOPE_K):
        self.hm = np.load(os.path.join(terrain_dir, 'heightmap.npy')).astype(np.float32)
        with io.open(os.path.join(terrain_dir, 'heightmap_meta.json'), encoding='utf-8') as f:
            self.bounds = json.load(f)['bounds']
        self.gh, self.gw = self.hm.shape
        gy, gx = np.gradient(self.hm)
        slope = np.hypot(gx, gy)
        slope = slope / (np.percentile(slope, 95) or 1.0)
        self.cost = np.clip(1.0 + slope_k * np.clip(slope, 0, 1.5), 1.0, 10.0)
        b = self.bounds
        self.mn, self.ms = self._merc(b['north']), self._merc(b['south'])

    @staticmethod
    def _merc(deg):
        return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))

    def cell(self, lon, lat):
        b = self.bounds
        i = (lon - b['west']) / (b['east'] - b['west']) * (self.gw - 1)
        j = (self.mn - self._merc(lat)) / (self.mn - self.ms) * (self.gh - 1)
        return int(round(j)), int(round(i))

    def lonlat(self, j, i):
        b = self.bounds
        lon = b['west'] + i / (self.gw - 1) * (b['east'] - b['west'])
        lat = 2 * math.degrees(math.atan(math.exp(
            self.mn - j / (self.gh - 1) * (self.mn - self.ms)))) - 90
        return round(lon, 5), round(lat, 5)

    def astar(self, start, goal):
        """start/goal: (lon, lat)。返回 [(lon, lat), ...]，找不到返回 None。"""
        j0, i0 = self.cell(*start)
        j1, i1 = self.cell(*goal)
        nbrs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
        openq = [(0.0, j0, i0)]
        g = {(j0, i0): 0.0}
        came = {}
        while openq:
            _, j, i = heapq.heappop(openq)
            if (j, i) == (j1, i1):
                break
            base = g[(j, i)]
            for dj, di, w in nbrs:
                nj, ni = j + dj, i + di
                if not (0 <= nj < self.gh and 0 <= ni < self.gw):
                    continue
                ng = base + self.cost[nj, ni] * w
                if ng < g.get((nj, ni), 1e18):
                    g[(nj, ni)] = ng
                    came[(nj, ni)] = (j, i)
                    heapq.heappush(openq, (ng + math.hypot(nj - j1, ni - i1), nj, ni))
        if (j1, i1) not in came and (j1, i1) != (j0, i0):
            return None
        seq = [(j1, i1)]
        cur = (j1, i1)
        while cur in came:
            cur = came[cur]
            seq.append(cur)
        seq.reverse()
        pts = [self.lonlat(j, i) for k, (j, i) in enumerate(seq)
               if k % SIMPLIFY_EVERY == 0 or k == len(seq) - 1]
        pts[0] = (round(start[0], 5), round(start[1], 5))
        pts[-1] = (round(goal[0], 5), round(goal[1], 5))
        return pts

    def route(self, waypoints):
        """多点依次寻路，拼接成一条折线。"""
        out = []
        for a, b in zip(waypoints, waypoints[1:]):
            seg = self.astar(a, b)
            if seg is None:
                seg = [a, b]
            if out:
                seg = seg[1:]
            out.extend(seg)
        return out

    def route_km(self, pts):
        total = 0.0
        for a, b in zip(pts, pts[1:]):
            dy = (b[1] - a[1]) * 111.32
            dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
            total += math.hypot(dx, dy)
        return total
