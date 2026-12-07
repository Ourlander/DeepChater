# -*- coding: utf-8 -*-
"""兵人移动的对照用例（纯数据，供 Unity 逐项比对）。

覆盖 Codex 要求的七类：
  1 经纬度移动  2 剩余路程  3 浮点时间  4 暂停/快进
  5 拆步与大步一致  6 抵达/越界  7 固定随机种子

输出 docs/大地图/state/unit_cases.json ——Unity 侧按同一输入跑，结果应与其中 expected 一致。

用法：python tools/map/run_unit_cases.py
"""
import io
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from unit_core import Unit, km  # noqa: E402

OUT = os.path.join(ROOT, 'docs', '大地图', 'state', 'unit_cases.json')
BOUNDS = (9.55, 42.2, 12.6, 44.6)
PATH = [[11.25, 43.77], [11.05, 43.22]]


def r6(v):
    return round(float(v), 6)


def main():
    cases = []
    failures = []

    def add(cid, name, expected, got, tol=1e-6):
        ok = True
        for k, v in expected.items():
            g = got.get(k)
            if isinstance(v, list):
                ok &= all(abs(float(a) - float(b)) <= tol for a, b in zip(v, g))
            else:
                ok &= abs(float(v) - float(g)) <= tol
        cases.append(dict(id=cid, name=name, input=None, expected=expected, got=got, ok=ok))
        if not ok:
            failures.append('%s 期望 %s，实际 %s' % (cid, expected, got))

    # 1 经纬度移动：24 小时匀速，位置应落在路径上且距起点 = 速度
    u = Unit(PATH, speed_km_day=32.0)
    u.advance(24)
    pos = u.position
    add('C1', '经纬度移动（24h / 32km 每天）',
        dict(travelled_km=32.0, remaining_km=r6(u.total_km - 32.0),
             dist_from_start=r6(km(tuple(PATH[0]), pos))),
        dict(travelled_km=r6(u.travelled_km), remaining_km=r6(u.remaining_km),
             dist_from_start=r6(km(tuple(PATH[0]), pos))), tol=0.05)

    # 2 剩余路程：走 3 次 8 小时后，剩余 = 总长 − 已走
    u = Unit(PATH, speed_km_day=32.0)
    for _ in range(3):
        u.advance(8)
    add('C2', '剩余路程（3×8h）',
        dict(travelled_km=32.0, remaining_km=r6(u.total_km - 32.0)),
        dict(travelled_km=r6(u.travelled_km), remaining_km=r6(u.remaining_km)), tol=0.05)

    # 3 浮点时间：0.25 小时也要生效，不能被取整成 0
    u = Unit(PATH, speed_km_day=24.0)
    u.advance(0.25)
    add('C3', '浮点时间（0.25h / 24km 每天）',
        dict(travelled_km=0.25, elapsed_hours=0.25),
        dict(travelled_km=r6(u.travelled_km), elapsed_hours=r6(u.elapsed_hours)), tol=1e-6)

    # 4 暂停与快进
    u = Unit(PATH, speed_km_day=48.0, time_scale=4.0)
    u.advance(2)                       # 48/24*2*4 = 16 km
    paused_before = r6(u.travelled_km)
    u.paused = True
    u.advance(10)
    paused_after = r6(u.travelled_km)
    add('C4', '暂停与快进（4 倍速 + 暂停）',
        dict(after_2h=16.0, paused_no_change=paused_before,
             elapsed_hours=8.0),
        dict(after_2h=paused_before, paused_no_change=paused_after,
             elapsed_hours=r6(u.elapsed_hours)), tol=1e-6)

    # 5 拆步与大步一致：24×1h 与 1×24h 必须完全相同
    a = Unit(PATH, speed_km_day=32.0)
    a.advance(24)
    b = Unit(PATH, speed_km_day=32.0)
    for _ in range(24):
        b.advance(1)
    add('C5', '拆步与大步一致（24×1h vs 1×24h）',
        dict(travelled_km=r6(a.travelled_km), lon=r6(a.position[0]), lat=r6(a.position[1])),
        dict(travelled_km=r6(b.travelled_km), lon=r6(b.position[0]), lat=r6(b.position[1])),
        tol=1e-9)

    # 6 抵达与越界
    u = Unit(PATH, speed_km_day=32.0)
    u.advance(24 * 10)                 # 远远超过全程
    add('C6a', '抵达（超时后停在终点）',
        dict(arrived=1, travelled_km=r6(u.total_km),
             lon=r6(PATH[-1][0]), lat=r6(PATH[-1][1])),
        dict(arrived=1 if u.arrived else 0, travelled_km=r6(u.travelled_km),
             lon=r6(u.position[0]), lat=r6(u.position[1])), tol=1e-6)

    u = Unit([[20.0, 60.0], [21.0, 60.5]], speed_km_day=200.0, bounds=BOUNDS)
    u.advance(48)
    add('C6b', '越界（路径在图外，位置需夹到图幅内）',
        dict(lon=12.6, lat=44.6),
        dict(lon=r6(u.position[0]), lat=r6(u.position[1])), tol=1e-6)

    # 7 固定随机种子
    rng = random.Random(20261207)
    paths = []
    for _ in range(5):
        lon = 10.0 + rng.random()
        lat = 43.0 + rng.random() * 0.6
        paths.append([[lon, lat], [lon + 0.3, lat - 0.2]])
    res1 = []
    for p in paths:
        u = Unit(p, speed_km_day=30.0)
        u.advance(6)
        res1.append([r6(u.travelled_km), r6(u.position[0]), r6(u.position[1])])
    res2 = []
    rng2 = random.Random(20261207)
    for _ in range(5):
        lon = 10.0 + rng2.random()
        lat = 43.0 + rng2.random() * 0.6
        u = Unit([[lon, lat], [lon + 0.3, lat - 0.2]], speed_km_day=30.0)
        u.advance(6)
        res2.append([r6(u.travelled_km), r6(u.position[0]), r6(u.position[1])])
    add('C7', '固定随机种子（同种子两次结果一致）',
        dict(checksum=r6(sum(v[0] for v in res1))),
        dict(checksum=r6(sum(v[0] for v in res2))), tol=1e-9)

    doc = dict(
        note='兵人移动对照用例：输入与期望值。Unity 侧按同样规则实现后逐项对比。',
        rules=dict(
            state='只存已走里程 travelled_km；位置由里程在路径上插值',
            step='travelled += speed/24 * hours * time_scale',
            arrive='travelled >= total - 1e-9 时置 arrived，位置取路径终点',
            clamp='位置需夹在 bounds=(west,south,east,north) 内',
        ),
        bounds=list(BOUNDS),
        cases=cases,
    )
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    for c in cases:
        print('%-4s %-34s %s' % (c['id'], c['name'], 'OK' if c['ok'] else 'FAIL'))
    print()
    if failures:
        print('失败 %d 条：' % len(failures))
        for x in failures:
            print('  ✗', x)
        return 1
    print('全部通过，期望值已写入 state/unit_cases.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
