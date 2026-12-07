# -*- coding: utf-8 -*-
"""兵人移动的参考实现：A* 野外寻路 + 按规则推进时间轴。

规则（见《兵人系统设计》）：
    速度 = 基础速度 × 地形系数(坡度) × 道路系数(距路 ≤0.5 km) × 补给系数
路线：pathfind.PathFinder 在地形上做 A*，单位可以走野外任意位置。

产出 docs/大地图/审查器/units_sim.js
"""
import io
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathfind import PathFinder  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(T, 'data')
TERRAIN = os.path.join(T, 'terrain')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'units_sim.js')

BASE_KM_DAY = {'infantry': 32.0, 'cavalry': 48.0, 'ranged': 30.0, 'garrison': 12.0}
HOURS = 96
ROAD_NEAR_KM = 0.5
ROAD_BONUS = 1.25


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def lonlat_km(a, b):
    dy = (b[1] - a[1]) * 111.32
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


def main():
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)
    gh, gw = hm.shape
    gy, gx = np.gradient(hm)
    slope = np.hypot(gx, gy) / 110.0
    mn, ms = merc(b['north']), merc(b['south'])

    rp_path = os.path.join(TERRAIN, 'road_paths.json')
    road_segs = []
    if os.path.exists(rp_path):
        with io.open(rp_path, encoding='utf-8') as f:
            rp = json.load(f)
        for r in rp['roads'].values():
            wps = r.get('waypoints') or []
            for i in range(len(wps) - 1):
                road_segs.append((wps[i], wps[i + 1]))

    def slope_at(lon, lat):
        i = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
        j = (mn - merc(lat)) / (mn - ms) * (gh - 1)
        if not (0 <= i < gw - 1 and 0 <= j < gh - 1):
            return 0.0
        return float(slope[int(j), int(i)])

    def terrain_factor(s):
        return 1.0 if s < 0.05 else (0.75 if s < 0.15 else 0.5)

    def near_road(lon, lat):
        p = [lon, lat]
        for a, c in road_segs:
            ax, ay = a
            cx, cy = c
            dx, dy = cx - ax, cy - ay
            L2 = dx * dx + dy * dy
            if L2 <= 1e-12:
                continue
            t = max(0.0, min(1.0, ((lon - ax) * dx + (lat - ay) * dy) / L2))
            if lonlat_km(p, [ax + t * dx, ay + t * dy]) <= ROAD_NEAR_KM:
                return True
        return False

    armies = [
        dict(id='unit_fi_1', side='pol_firenze', kind='infantry', strength=180,
             target=[11.05, 43.22]),
        dict(id='unit_si_1', side='pol_siena', kind='cavalry', strength=90,
             target=[11.05, 42.95]),
        dict(id='unit_pi_1', side='pol_firenze', kind='garrison', strength=60,
             target=[10.55, 43.55]),
        dict(id='unit_lu_1', side='pol_lucca', kind='ranged', strength=70,
             target=[10.75, 43.62]),
    ]
    starts = {
        'unit_fi_1': [11.25, 43.77],
        'unit_si_1': [11.33, 43.32],
        'unit_pi_1': [10.40, 43.72],
        'unit_lu_1': [10.50, 43.84],
    }

    pf = PathFinder()
    units_out = []
    for u in armies:
        start = starts[u['id']]
        route = pf.route([tuple(start), tuple(u['target'])])
        route_km = pf.route_km(route)

        pos = list(route[0])
        idx = 1
        supply = 0.9
        km_done = 0.0
        samples = [dict(t=0, lon=round(pos[0], 4), lat=round(pos[1], 4),
                        h=0.0, km=0.0, road=0)]
        arrived = False
        for h in range(1, HOURS + 1):
            remain_budget = BASE_KM_DAY.get(u['kind'], 30.0) / 24.0
            remain_budget *= terrain_factor(slope_at(pos[0], pos[1]))
            if near_road(pos[0], pos[1]):
                remain_budget *= ROAD_BONUS
            supply = max(0.0, supply - 0.004)
            if supply < 0.5:
                remain_budget *= 0.6 + 0.8 * supply

            while remain_budget > 1e-6 and idx < len(route):
                nxt = route[idx]
                d = lonlat_km(pos, nxt)
                if d <= remain_budget:
                    pos = list(nxt)
                    idx += 1
                    km_done += d
                    remain_budget -= d
                else:
                    k = remain_budget / d
                    prev = list(pos)
                    pos = [pos[0] + (nxt[0] - pos[0]) * k,
                           pos[1] + (nxt[1] - pos[1]) * k]
                    km_done += lonlat_km(prev, pos)
                    remain_budget = 0.0

            if idx >= len(route):
                arrived = True
                samples.append(dict(t=h, lon=round(pos[0], 4), lat=round(pos[1], 4),
                                    h=0.0, km=round(km_done, 2), road=0, arrived=1))
                break

            nxt = route[min(idx, len(route) - 1)]
            heading = math.degrees(math.atan2(nxt[0] - pos[0], nxt[1] - pos[1])) % 360
            samples.append(dict(t=h, lon=round(pos[0], 4), lat=round(pos[1], 4),
                                h=round(heading, 1), km=round(km_done, 2),
                                road=1 if near_road(pos[0], pos[1]) else 0))

        units_out.append(dict(
            id=u['id'], side=u['side'], kind=u['kind'], strength=u['strength'],
            target=u['target'],
            route=[[round(x, 4), round(y, 4)] for x, y in route],
            route_km=round(route_km, 1),
            samples=samples,
        ))
        print('%s %-9s 路线 %5.1f km，%s' % (
            u['id'], u['kind'], route_km,
            ('%d 小时到达' % samples[-1]['t']) if arrived else '96 小时未到'))

    doc = dict(
        note='兵人移动参考实现：A* 野外寻路 + 速度=基础×地形(坡度)×道路(≤0.5km)×补给；步进 1 小时',
        hours=HOURS,
        rules=dict(base_km_day=BASE_KM_DAY, road_near_km=ROAD_NEAR_KM,
                   road_bonus=ROAD_BONUS,
                   terrain='坡度<0.05→1.0；0.05–0.15→0.75；>0.15→0.5'),
        units=units_out,
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_units_sim.py 生成，勿手改\nwindow.UNITS_SIM = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('已输出 units_sim.js')
    return 0


if __name__ == '__main__':
    sys.exit(main())
