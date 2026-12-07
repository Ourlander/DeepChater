# -*- coding: utf-8 -*-
"""模拟运行时缩放，检查分级切换是否平滑。

逐档扫 zoom 0.00 → 3.00（步长 0.05），统计每档新增的对象数，
找出「一步之内冒出太多东西」的突变点——这些在游戏里表现为闪一下。

用法：python tools/map/simulate_zoom.py
"""
import io
import json
import math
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


def reverse_scan(items, label, errors):
    """从 zoom 3 缩回 0，逐档对比正反两次的可见集合。"""
    prev_ids = {o['id'] for o in items if o.get('lod_min_zoom', 0) <= 3.0 + 1e-9}
    z = round(2.95, 2)
    while z >= -1e-9:
        ids = {o['id'] for o in items if o.get('lod_min_zoom', 0) <= z + 1e-9}
        if not ids <= prev_ids:
            added = ids - prev_ids
            errors.append('%s 缩小时在 zoom %.2f 反而新增：%s'
                          % (label, z, sorted(added)[:3]))
        prev_ids = ids
        z = round(z - STEP, 2)


def histogram(items, label):
    """出现阈值的分布：任何 0.1 宽度的桶里不该挤进太多对象。"""
    vals = [o.get('lod_min_zoom', 0) for o in items]
    buckets = {}
    for v in vals:
        buckets[round(math.floor(v * 10) / 10, 1)] = buckets.get(round(math.floor(v * 10) / 10, 1), 0) + 1
    worst = max(buckets.items(), key=lambda kv: kv[1])
    print('%s 出现阈值分布（0.1 桶）：%s' % (label, ', '.join(
        '%.1f:%d' % (k, buckets[k]) for k in sorted(buckets))))
    return worst, len(items)


def main():
    locs = load('locations.json')
    roads = load('roads.json')
    errors = []

    print('地点 %d 个，道路 %d 条' % (len(locs), len(roads)))
    zw = scan(locs, len(locs), '聚落', errors)
    rw = scan(roads, len(roads), '道路', errors)
    print('聚落最大单步新增：zoom %.2f 时 +%d' % (zw[0], zw[2]))
    print('道路最大单步新增：zoom %.2f 时 +%d' % (rw[0], rw[2]))

    reverse_scan(locs, '聚落', errors)
    reverse_scan(roads, '道路', errors)

    worst_l, total_l = histogram(locs, '聚落')
    worst_r, total_r = histogram(roads, '道路')
    if worst_l[1] > max(8, total_l * 0.35):
        errors.append('聚落有 %.1f 档挤了 %d 个（总量 %d）' % (worst_l[0], worst_l[1], total_l))
    if worst_r[1] > max(12, total_r * 0.35):
        errors.append('道路有 %.1f 档挤了 %d 条（总量 %d）' % (worst_r[0], worst_r[1], total_r))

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
