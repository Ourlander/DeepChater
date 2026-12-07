# -*- coding: utf-8 -*-
"""兵人移动的参考实现：按《兵人系统设计》的规则推进时间轴。

规则：速度 = 基础速度 × 地形系数(坡度) × 道路系数(距路 ≤0.5km) × 补给系数
步进单位 1 小时；输出时间轴给审查器回放，也作为 Unity 侧对照实现。

产出 docs/大地图/审查器/units_sim.js
"""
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
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'units_sim.js')

BASE_KM_DAY = {'infantry': 32.0, 'cavalry': 48.0, 'ranged': 30.0, 'garrison': 12.0}
HOURS = 72
ROAD_NEAR_KM = 0.5
ROAD_BONUS = 1.25


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def lonlat_km(a, b):
    dy = (b[1] - a[1]) * 111.32
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)
    gh, gw = hm.shape
    gy, gx = np.gradient(hm)
    slope = np.hypot(gx, gy) / 110.0          # 近似「米/米」
    mn, ms = merc(b['north']), merc(b['south'])

    # 道路折线（A* 结果），用于判断"是否在路上"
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
        if s < 0.05:
            return 1.0
        if s < 0.15:
            return 0.75
        return 0.5

    def near_road(lon, lat):
        p = [lon, lat]
        for a, c in road_segs:
            # 点到线段距离（近似平面）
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

    # 演示编队：与 units_demo 一致
    armies = [
        dict(id='unit_fi_1', side='pol_firenze', kind='infantry', strength=180,
             path=[[11.25, 43.77], [11.10, 43.55], [10.95, 43.40], [11.05, 43.22]]),
        dict(id='unit_si_1', side='pol_siena', kind='cavalry', strength=90,
             path=[[11.33, 43.32], [11.15, 43.20], [10.98, 43.10], [11.05, 42.95]]),
        dict(id='unit_pi_1', side='pol_firenze', kind='garrison', strength=60,
             path=[[10.40, 43.72], [10.45, 43.60], [10.55, 43.55]]),
        dict(id='unit_lu_1', side='pol_lucca', kind='ranged', strength=70,
             path=[[10.50, 43.84], [10.65, 43.75], [10.75, 43.62]]),
    ]

    units_out = []
    for u in armies:
        path = u['path']
        leg = 1
        pos = list(path[0])
        supply = 0.9
        samples = [dict(t=0, lon=round(pos[0], 4), lat=round(pos[1], 4),
                        h=0.0, km=0.0, road=0)]
        km_done = 0.0
        for h in range(1, HOURS + 1):
            target = path[min(leg, len(path) - 1)]
            d = lonlat_km(pos, target)
            if d < 0.5:
                if leg >= len(path) - 1:
                    samples.append(dict(t=h, lon=round(pos[0], 4), lat=round(pos[1], 4),
                                        h=0.0, km=round(km_done, 2), road=0, arrived=1))
                    break
                leg += 1
                target = path[leg]
                d = lonlat_km(pos, target)
            s = slope_at(pos[0], pos[1])
            on_road = near_road(pos[0], pos[1])
            speed = (BASE_KM_DAY.get(u['kind'], 30.0) / 24.0) * terrain_factor(s)
            if on_road:
                speed *= ROAD_BONUS
            supply = max(0.0, supply - 0.004)
            if supply < 0.5:
                speed *= 0.6 + 0.8 * supply
            step = min(d, speed)
            if d > 1e-6:
                k = step / d
                pos = [pos[0] + (target[0] - pos[0]) * k,
                       pos[1] + (target[1] - pos[1]) * k]
            km_done += step
            heading = math.degrees(math.atan2(target[0] - pos[0], target[1] - pos[1])) % 360
            samples.append(dict(t=h, lon=round(pos[0], 4), lat=round(pos[1], 4),
                                h=round(heading, 1), km=round(km_done, 2),
                                road=1 if on_road else 0))
        units_out.append(dict(id=u['id'], side=u['side'], kind=u['kind'],
                              strength=u['strength'], samples=samples))

    doc = dict(
        note='兵人移动参考实现：速度=基础×地形(坡度)×道路(≤0.5km)×补给；步进 1 小时',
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

    for u in units_out:
        last = u['samples'][-1]
        print('%s %-14s 走了 %5.1f km，用时 %2d 小时%s'
              % (u['id'], u['kind'], last['km'], last['t'],
                 '（已到达）' if last.get('arrived') else ''))
    print('已输出 units_sim.js')
    return 0


if __name__ == '__main__':
    sys.exit(main())
