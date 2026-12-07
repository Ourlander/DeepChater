# -*- coding: utf-8 -*-
"""模拟运行时缩放，检查分级切换是否平滑。

逐档扫 zoom 0.00 → 3.00（步长 0.05），统计每档新增的对象数，
找出「一步之内冒出太多东西」的突变点——这些在游戏里表现为闪一下。

用法：python tools/map/simulate_zoom.py
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data')

STEP = 0.05
MAX_JUMP_RATIO = 0.30   # 单步新增不超过总量的 30%
MAX_JUMP_ABS = 12       # 单步新增不超过 12 个对象


def load(name):
    with io.open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def scan(items, total, label, errors):
    prev = 0
    worst = (0, 0.0, 0)
    z = 0.0
    seen = set()
    while z <= 3.0 + 1e-9:
        vis = [o for o in items if o.get('lod_min_zoom', 0) <= z + 1e-9]
        ids = {o['id'] for o in vis}
        if not seen <= ids:
            gone = seen - ids
            errors.append('%s 在 zoom %.2f 有对象消失：%s' % (label, z, sorted(gone)[:3]))
        seen = ids
        added = len(vis) - prev
        if added > worst[2]:
            worst = (z, round(z, 2), added)
        if added > max(MAX_JUMP_ABS, total * MAX_JUMP_RATIO):
            errors.append('%s 在 zoom %.2f 一步新增 %d 个（总量 %d），突变'
                          % (label, z, added, total))
        prev = len(vis)
        z = round(z + STEP, 2)
    return worst


def main():
    locs = load('locations.json')
    roads = load('roads.json')
    errors = []

    print('地点 %d 个，道路 %d 条' % (len(locs), len(roads)))
    zw = scan(locs, len(locs), '聚落', errors)
    rw = scan(roads, len(roads), '道路', errors)
    print('聚落最大单步新增：zoom %.2f 时 +%d' % (zw[0], zw[2]))
    print('道路最大单步新增：zoom %.2f 时 +%d' % (rw[0], rw[2]))

    # 各档可见数量（按 0.25 步长打印）
    print()
    print('%-6s %-6s %-6s' % ('zoom', '聚落', '道路'))
    z = 0.0
    while z <= 3.0 + 1e-9:
        n1 = sum(1 for o in locs if o.get('lod_min_zoom', 0) <= z + 1e-9)
        n2 = sum(1 for o in roads if o.get('lod_min_zoom', 0) <= z + 1e-9)
        print('%-6.2f %-6d %-6d' % (z, n1, n2))
        z = round(z + 0.25, 2)

    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条：分级切换平滑，无对象消失')
    return 0


if __name__ == '__main__':
    sys.exit(main())
