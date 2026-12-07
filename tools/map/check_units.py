# -*- coding: utf-8 -*-
"""校验兵人模拟输出（units_sim.js）是否自洽。

检查：里程单调不减、位置在图幅内、每小时位移不超过规则允许的上限、无 NaN。
用法：python tools/map/check_units.py
"""
import io
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIM = os.path.join(ROOT, 'docs', '大地图', '审查器', 'units_sim.js')
BOUNDS = dict(west=9.55, east=12.6, south=42.2, north=44.6)


def main():
    if not os.path.exists(SIM):
        print('缺少 units_sim.js，先跑 tools/map/build_units_sim.py')
        return 1
    text = io.open(SIM, encoding='utf-8').read()
    m = re.search(r'window\.UNITS_SIM\s*=\s*(\{.*\});\s*$', text, re.S)
    if not m:
        print('units_sim.js 格式不对')
        return 1
    doc = json.loads(m.group(1))
    base = doc['rules']['base_km_day']
    bonus = doc['rules']['road_bonus']

    def km(a, b):
        dy = (b[1] - a[1]) * 111.32
        dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
        return math.hypot(dx, dy)

    errors = []
    for u in doc['units']:
        # 路线自洽：route_km 与折线长度一致，且不超过直线距离的 2.5 倍
        if u.get('route'):
            rk = sum(km(a, b) for a, b in zip(u['route'], u['route'][1:]))
            if abs(rk - u.get('route_km', 0)) > max(0.5, rk * 0.02):
                errors.append('%s 的 route_km(%.1f) 与折线长度(%.1f) 不符'
                              % (u['id'], u.get('route_km', 0), rk))
            straight = km(u['route'][0], u['route'][-1])
            if straight > 0 and rk / straight > 2.5:
                errors.append('%s 绕行过多：%.1f km 对直线 %.1f km' % (u['id'], rk, straight))
        s = u['samples']
        if len(s) < 2:
            errors.append('%s 采样点不足' % u['id'])
            continue
        cap = base.get(u['kind'], 30.0) / 24.0 * bonus * 1.05
        prev_km = -1
        for a, b in zip(s, s[1:]):
            for k in ('lon', 'lat', 'km'):
                if not isinstance(b[k], (int, float)) or math.isnan(b[k]):
                    errors.append('%s 在 t=%s 的 %s 非数值' % (u['id'], b['t'], k))
            if b['km'] < prev_km - 1e-6:
                errors.append('%s 里程回退：t=%s 从 %.2f 到 %.2f'
                              % (u['id'], b['t'], prev_km, b['km']))
            prev_km = b['km']
            if not (BOUNDS['west'] <= b['lon'] <= BOUNDS['east'] and
                    BOUNDS['south'] <= b['lat'] <= BOUNDS['north']):
                errors.append('%s 位置越界：%.3f,%.3f' % (u['id'], b['lon'], b['lat']))
            step_km = b['km'] - a['km']
            dt = max(1, b['t'] - a['t'])
            if step_km / dt > cap:
                errors.append('%s 在 t=%s 速度超上限：%.2f km/h > %.2f'
                              % (u['id'], b['t'], step_km / dt, cap))
        print('%-14s %-10s 采样 %2d，共走 %5.1f km，用时 %2d 小时%s'
              % (u['id'], u['kind'], len(s), s[-1]['km'], s[-1]['t'],
                 '，已到达' if s[-1].get('arrived') else ''))

    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors[:10]:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
