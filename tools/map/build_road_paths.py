# -*- coding: utf-8 -*-
"""按地形为陆路找路径，产出 waypoints。

在 DEM 上做 A*（翻越高差代价更高），让道路沿河谷、绕山脊，而不是两点直线。
只写 terrain/road_paths.json，不动 roads.json 的 id 与已有字段。

用法：python tools/map/build_road_paths.py
"""
import heapq
import io
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(T, 'data')
TERRAIN = os.path.join(T, 'terrain')
SIMPLIFY_EVERY = 8          # 每 8 个格点保留一个 waypoint


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def main():
    with io.open(os.path.join(DATA, 'roads.json'), encoding='utf-8') as f:
        roads = json.load(f)
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)

    gh, gw = hm.shape
    gy, gx = np.gradient(hm)
    slope = np.sqrt(gx * gx + gy * gy)
    slope = slope / (np.percentile(slope, 95) or 1.0)
    cost = np.clip(1.0 + 6.0 * np.clip(slope, 0, 1.5), 1.0, 10.0)
    mn, ms = merc(b['north']), merc(b['south'])

    def to_cell(lon, lat):
        i = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
        j = (mn - merc(lat)) / (mn - ms) * (gh - 1)
        return int(round(j)), int(round(i))

    def to_lonlat(j, i):
        lon = b['west'] + i / (gw - 1) * (b['east'] - b['west'])
        lat = 2 * math.degrees(math.atan(math.exp(mn - j / (gh - 1) * (mn - ms)))) - 90
        return round(lon, 5), round(lat, 5)

    nbrs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]

    paths = {}
    total = 0
    for r in roads:
        if r.get('mode') != 'land':
            continue
        a, c = locs.get(r['from_id']), locs.get(r['to_id'])
        if not a or not c:
            continue
        j0, i0 = to_cell(a['lon'], a['lat'])
        j1, i1 = to_cell(c['lon'], c['lat'])

        # A*：代价按坡度，启发式用格距
        openq = [(0.0, j0, i0)]
        gscore = {(j0, i0): 0.0}
        came = {}
        found = False
        while openq:
            _, j, i = heapq.heappop(openq)
            if (j, i) == (j1, i1):
                found = True
                break
            base = gscore[(j, i)]
            for dj, di, w in nbrs:
                nj, ni = j + dj, i + di
                if not (0 <= nj < gh and 0 <= ni < gw):
                    continue
                ng = base + cost[nj, ni] * w
                if ng < gscore.get((nj, ni), 1e18):
                    gscore[(nj, ni)] = ng
                    came[(nj, ni)] = (j, i)
                    h = math.hypot(nj - j1, ni - i1)
                    heapq.heappush(openq, (ng + h, nj, ni))
        if not found:
            continue

        # 回溯
        seq = [(j1, i1)]
        cur = (j1, i1)
        while cur in came:
            cur = came[cur]
            seq.append(cur)
        seq.reverse()

        wps = [to_lonlat(j, i) for k, (j, i) in enumerate(seq)
               if k % SIMPLIFY_EVERY == 0 or k == len(seq) - 1]
        paths[r['id']] = dict(waypoints=[[lon, lat] for lon, lat in wps],
                              cells=len(seq))
        total += 1

    out = dict(
        note='按 DEM 坡度 A* 求得的道路路径；只给 3D 沙盘用，不改变 roads.json',
        grid=[gh, gw],
        road_count=total,
        roads=paths,
    )
    with io.open(os.path.join(TERRAIN, 'road_paths.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False)
    print('已输出 road_paths.json：%d 条陆路' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
