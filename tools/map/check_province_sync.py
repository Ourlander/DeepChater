# -*- coding: utf-8 -*-
"""校验 2D 行省填充与 3D 边界是否一致。

两者理论上来自同一次地形加权划分：
  province_merc.npz → borders.json（3D）
  province_lcc.npz  → 2D 行省色块
但它们是分别落盘的，如果只重跑其中一个就会不一致。这里交叉验证。

用法：python tools/map/check_province_sync.py
"""
import io
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
TERRAIN = os.path.join(T, 'terrain')


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def unmerc(v):
    return math.degrees(2 * math.atan(math.exp(v)) - math.pi / 2)


def main():
    errors = []
    pm_path = os.path.join(TERRAIN, 'province_merc.npz')
    pl_path = os.path.join(TERRAIN, 'province_lcc.npz')
    bd_path = os.path.join(TERRAIN, 'borders.json')
    for p in (pm_path, pl_path, bd_path):
        if not os.path.exists(p):
            print('缺少 %s' % os.path.basename(p))
            return 1

    merc_labels = np.load(pm_path)['labels']
    lcc_labels = np.load(pl_path)['labels']
    with io.open(bd_path, encoding='utf-8') as f:
        borders = json.load(f)
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']

    GH, G = merc_labels.shape
    lh, lw = lcc_labels.shape
    mn, ms = merc(b['north']), merc(b['south'])

    # LCC 图幅范围（与 build_province_terrain 一致）
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)
    project = btm.project
    corners = [project(b['west'], b['south']), project(b['east'], b['north']),
               project(b['west'], b['north']), project(b['east'], b['south'])]
    x0 = min(c[0] for c in corners)
    x1 = max(c[0] for c in corners)
    y0 = min(c[1] for c in corners)
    y1 = max(c[1] for c in corners)

    # 1) 墨卡托网格 → LCC 网格，逐格比对标签
    total = 0
    same = 0
    for j in range(0, GH, 2):
        lat = unmerc(mn - (j + 0.5) / GH * (mn - ms))
        for i in range(0, G, 2):
            lon = b['west'] + (i + 0.5) / G * (b['east'] - b['west'])
            px, py = project(lon, lat)
            u = (px - x0) / (x1 - x0)
            v = 1.0 - (py - y0) / (y1 - y0)
            ci = int(u * (lw - 1))
            cj = int(v * (lh - 1))
            if not (0 <= ci < lw and 0 <= cj < lh):
                continue
            total += 1
            if lcc_labels[cj, ci] == merc_labels[j, i]:
                same += 1
    rate = same / total if total else 0
    print('2D 与 3D 标签一致率 %.2f%%（抽样 %d 格）' % (rate * 100, total))
    if rate < 0.95:
        errors.append('2D 与 3D 的行省划分一致率只有 %.1f%%，可能只重跑了其中一个'
                      % (rate * 100))

    # 2) 每个边界线段两侧的标签必须不同（线段落在格子边上，需在两侧各取一格）
    bad = 0
    checked = 0
    for key in ('polity', 'province'):
        for item in borders.get(key, []):
            seg = item['seg'] if isinstance(item, dict) else item
            (lon1, lat1), (lon2, lat2) = seg[0], seg[1]
            fi = ((lon1 + lon2) / 2 - b['west']) / (b['east'] - b['west']) * (G - 1)
            fj = (mn - merc((lat1 + lat2) / 2)) / (mn - ms) * (GH - 1)
            if abs(lon1 - lon2) < abs(lat1 - lat2):
                cells = [(int(fi - 0.6), int(fj)), (int(fi + 0.6), int(fj))]
            else:
                cells = [(int(fi), int(fj - 0.6)), (int(fi), int(fj + 0.6))]
            if any(not (0 <= c[0] < G and 0 <= c[1] < GH) for c in cells):
                continue
            checked += 1
            a = merc_labels[cells[0][1], cells[0][0]]
            c = merc_labels[cells[1][1], cells[1][0]]
            if a == c:
                bad += 1
    print('边界线段 %d 条，落在同一标签内部的 %d 条' % (checked, bad))
    if checked and bad > checked * 0.05:
        errors.append('%d/%d 条边界线没有落在划分边界上' % (bad, checked))

    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
