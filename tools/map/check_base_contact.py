# -*- coding: utf-8 -*-
"""基座贴地接触采样（替代「中心点命中」）。

Codex 指出：87 个中心采样不等于基座贴地——台基有厚度，坡上会翘边或悬空。
这里按每个聚落的台基半径，在圆周上采样地形，算出：
  - 悬空量 gap = 台基底面 − 该圈最低地形
  - 穿插量 pen = 该圈最高地形 − 台基底面

用法：python tools/map/check_base_contact.py
"""
import io
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
CAMPAIGN = os.path.join(T, 'campaign')
TERRAIN = os.path.join(T, 'terrain')

TILE_DEPTH = 3.0        # 台基圆柱厚度（世界单位，2026-12-07 加深以覆盖坡地）
TILE_CENTER_Z = -1.33   # 台基圆心相对聚落 z 的偏移
BOTTOM = TILE_CENTER_Z - TILE_DEPTH / 2   # = -0.53
TOP = TILE_CENTER_Z + TILE_DEPTH / 2      # = +0.17
FLOAT_TOL = 0.02        # 超过 0.02 单位（20cm）视为可见悬空


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def main():
    with io.open(os.path.join(CAMPAIGN, 'placement.json'), encoding='utf-8') as f:
        place = json.load(f)
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)
    gh, gw = hm.shape
    mn, ms = merc(b['north']), merc(b['south'])
    W = place['world_width']
    D = place['world_depth']
    exag = place.get('height_exaggeration', 2.4)

    def terrain_z(x, y):
        nx = x / W + 0.5
        ny = 0.5 - y / D
        i = min(gw - 1, max(0, int(round(nx * (gw - 1)))))
        j = min(gh - 1, max(0, int(round(ny * (gh - 1)))))
        raw = float(hm[j, i])
        return -0.4 if raw <= 0 else raw / 1000.0 * exag

    rows = []
    for s in place['settlements']:
        r = s.get('terrace_r') or 0.0
        sc = s.get('scale', 1.0)
        bottom = s['z'] + BOTTOM * sc
        top = s['z'] + TOP * sc
        samples = []
        ring = 16
        for k in range(ring):
            a = 2 * math.pi * k / ring
            samples.append(terrain_z(s['x'] + math.cos(a) * r, s['y'] + math.sin(a) * r))
        samples.append(terrain_z(s['x'], s['y']))
        tmin, tmax = min(samples), max(samples)
        gap = bottom - tmin               # >0 表示底面高于最低地形 → 悬空
        pen = tmax - bottom               # >0 表示地形插进台基
        poke = tmax - top                 # >0 表示地形冒出台基顶面
        rows.append(dict(id=s['id'], kind=s['kind'], r=round(r, 2), gap=round(gap, 3),
                         pen=round(pen, 3), poke=round(poke, 3)))

    gaps = sorted(rows, key=lambda x: -x['gap'])
    floats = [r for r in rows if r['gap'] > FLOAT_TOL]
    pokes = [r for r in rows if r['poke'] > 0.05]

    print('聚落 %d 个，台基半径 %.2f–%.2f 世界单位' % (
        len(rows), min(r['r'] for r in rows), max(r['r'] for r in rows)))
    print('悬空 > %.2f 单位的：%d 个' % (FLOAT_TOL, len(floats)))
    for r in gaps[:6]:
        print('  %-20s %-8s r=%.2f  gap=%.3f  pen=%.3f  poke=%.3f'
              % (r['id'], r['kind'], r['r'], r['gap'], r['pen'], r['poke']))
    print('地形冒出台基顶面 > 0.05 的：%d 个' % len(pokes))
    for r in sorted(pokes, key=lambda x: -x['poke'])[:5]:
        print('  %-20s %-8s poke=%.3f' % (r['id'], r['kind'], r['poke']))

    worst_gap = max(r['gap'] for r in rows)
    worst_poke = max(r['poke'] for r in rows)
    print()
    print('最大悬空 %.3f 单位，最大冒出 %.3f 单位' % (worst_gap, worst_poke))
    if floats:
        print('结论：有 %d 个聚落在坡上可见悬空，需要把台基加厚或下沉' % len(floats))
        return 1
    if pokes:
        print('结论：基座贴地合格，但 %d 个聚落有地形冒出顶面（视觉上可接受，暂不处理）' % len(pokes))
        return 0
    print('结论：基座贴地合格')
    return 0


if __name__ == '__main__':
    sys.exit(main())
