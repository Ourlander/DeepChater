# -*- coding: utf-8 -*-
"""带缓存与分层的地形寻路。

问题：全图 2406×2221 网格上单条 A* 约 4 秒，100 个请求要 400 秒，游戏里不可能放主线程。
做法：
  1. 分层：先在 1/4 粗网格上找大方向，再在走廊内做细网格 A*
  2. 缓存：起终点量化后做键，命中直接返回
  3. 队列：调用方攒请求批量处理（本文件提供 process_queue）

用法：
    pf = PathFinder()
    route = pf.route(start, goal)        # 自动走缓存 + 分层
    批量：results = pf.process_queue(reqs)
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
COARSE = 4                 # 分层倍数
CORRIDOR = 10              # 细网格搜索窗口（粗格数）
SIMPLIFY_EVERY = 6


class PathFinder:
    def __init__(self, terrain_dir=TERRAIN, slope_k=SLOPE_K,
                 coarse=COARSE, cache_size=512, quant=3):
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

        # 粗网格代价：块内取平均（块内起伏大则代价高，鼓励绕开）
        ch, cw = self.gh // coarse, self.gw // coarse
        self.coarse = coarse
        self.cost_c = self.cost[:ch * coarse, :cw * coarse].reshape(
            ch, coarse, cw, coarse).mean(axis=(1, 3))
        self.cgh, self.cgw = ch, cw

        # 长距离用的 1/2 降采样网格
        self.cost_h = self.cost[:self.gh // 2 * 2, :self.gw // 2 * 2].reshape(
            self.gh // 2, 2, self.gw // 2, 2).mean(axis=(1, 3))
        self.cache = {}
        self.cache_size = cache_size
        self.quant = quant
        self.cache_hit = 0
        self.cache_miss = 0

    @staticmethod
    def _merc(deg):
        return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))

    # ---------- 坐标 ----------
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

    def _key(self, start, goal):
        return (round(start[0], self.quant), round(start[1], self.quant),
                round(goal[0], self.quant), round(goal[1], self.quant))

    # ---------- A* ----------
    def _astar_grid(self, cost, j0, i0, j1, i1, window=None, box=None):
        h, w = cost.shape
        jlo, jhi = 0, h - 1
        ilo, ihi = 0, w - 1
        if box is not None:
            jlo, jhi, ilo, ihi = box
        elif window is not None:
            jlo = max(0, min(j0, j1) - window)
            jhi = min(h - 1, max(j0, j1) + window)
            ilo = max(0, min(i0, i1) - window)
            ihi = min(w - 1, max(i0, i1) + window)

        openq = [(0.0, j0, i0)]
        g = {(j0, i0): 0.0}
        came = {}
        nbrs = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142))
        while openq:
            _, j, i = heapq.heappop(openq)
            if j == j1 and i == i1:
                break
            base = g[(j, i)]
            for dj, di, wgt in nbrs:
                nj, ni = j + dj, i + di
                if not (jlo <= nj <= jhi and ilo <= ni <= ihi):
                    continue
                ng = base + cost[nj, ni] * wgt
                if ng < g.get((nj, ni), 1e18):
                    g[(nj, ni)] = ng
                    came[(nj, ni)] = (j, i)
                    heapq.heappush(openq, (ng + math.hypot(nj - j1, ni - i1), nj, ni))
        if (j1, i1) not in came and (j0, i0) != (j1, i1):
            return None
        seq = [(j1, i1)]
        cur = (j1, i1)
        while cur in came:
            cur = came[cur]
            seq.append(cur)
        seq.reverse()
        return seq

    def _astar_grid_box(self, cost, j0, i0, j1, i1, jlo, jhi, ilo, ihi):
        return self._astar_grid(cost, j0, i0, j1, i1, window=None,
                             box=(jlo, jhi, ilo, ihi))

    def _coarse_waypoints(self, j0, i0, j1, i1):
        c = self.coarse
        cj0, ci0 = j0 // c, i0 // c
        cj1, ci1 = min(self.cgh - 1, j1 // c), min(self.cgw - 1, i1 // c)
        seq = self._astar_grid(self.cost_c, cj0, ci0, cj1, ci1)
        if not seq:
            return [(j0, i0), (j1, i1)]
        pts = [(min(self.gh - 1, cj * c + c // 2), min(self.gw - 1, ci * c + c // 2))
               for cj, ci in seq]
        pts[0] = (j0, i0)
        pts[-1] = (j1, i1)
        return pts

    def route(self, start, goal):
        key = self._key(start, goal)
        if key in self.cache:
            self.cache_hit += 1
            return [tuple(p) for p in self.cache[key]]
        self.cache_miss += 1
        j0, i0 = self.cell(*start)
        j1, i1 = self.cell(*goal)

        # 分层：粗网格只用来圈定走廊，细搜索仍求最优，避免被粗点强行拉长
        waypoints = self._coarse_waypoints(j0, i0, j1, i1)
        js = [p[0] for p in waypoints]
        ks = [p[1] for p in waypoints]
        jlo = max(0, min(js) - CORRIDOR)
        jhi = min(self.gh - 1, max(js) + CORRIDOR)
        ilo = max(0, min(ks) - CORRIDOR)
        ihi = min(self.gw - 1, max(ks) + CORRIDOR)
        span = max(abs(j1 - j0), abs(i1 - i0))
        if span > 300:
            # 长距离用 1/2 网格，路径再映射回全分辨率
            fine_h = self._astar_grid_box(self.cost_h, j0 // 2, i0 // 2, j1 // 2, i1 // 2,
                                          jlo // 2, jhi // 2, ilo // 2, ihi // 2)
            fine = [(min(self.gh - 1, j * 2), min(self.gw - 1, i * 2)) for j, i in fine_h] if fine_h else None
        else:
            fine = self._astar_grid_box(self.cost, j0, i0, j1, i1, jlo, jhi, ilo, ihi)
        if fine is None:
            fine = self._astar_grid(self.cost, j0, i0, j1, i1)
        if fine is None:
            fine = [(j0, i0), (j1, i1)]
        pts = [self.lonlat(j, i) for k, (j, i) in enumerate(fine)
               if k % SIMPLIFY_EVERY == 0 or k == len(fine) - 1]
        pts[0] = (round(start[0], 5), round(start[1], 5))
        pts[-1] = (round(goal[0], 5), round(goal[1], 5))

        if len(self.cache) >= self.cache_size:
            self.cache.pop(next(iter(self.cache)))
        self.cache[key] = pts
        return pts

    def process_queue(self, requests):
        """批量处理请求，返回 [(id, route, km), ...]。"""
        out = []
        for rid, a, b in requests:
            r = self.route(a, b)
            out.append((rid, r, self.route_km(r)))
        return out

    def route_km(self, pts):
        total = 0.0
        for a, b in zip(pts, pts[1:]):
            dy = (b[1] - a[1]) * 111.32
            dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
            total += math.hypot(dx, dy)
        return total
