# -*- coding: utf-8 -*-
"""全欧三级省格（地形加权版）：斜切四分 + 顶点按坡度扰动。

思路：
  平原上边界接近直；山地/丘陵上边界多拐几下，看起来像顺着地形走。
  扰动幅度由 z7 DEM 的局部坡度决定，方向由坐标哈希决定，两次生成结果一致。

仍是最小省格的**几何细分**，不是史料县界。

产出 docs/大地图/审查器/l1_provinces_lod3.js
"""
import io
import json
import math
import os
import sys

import numpy as np

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')


def stable_angle(cx, cy):
    h = int(abs(cx * 10007 + cy * 13007)) % 1000003
    return (h % 360) * math.pi / 180.0


def clip(poly, normal, offset):
    out = []
    n = len(poly)
    d = [p[0] * normal[0] + p[1] * normal[1] - offset for p in poly]
    for i in range(n):
        j = (i + 1) % n
        if d[i] >= 0:
            out.append(poly[i])
        if (d[i] >= 0) != (d[j] >= 0):
            t = d[i] / (d[i] - d[j])
            out.append([poly[i][0] + (poly[j][0] - poly[i][0]) * t,
                        poly[i][1] + (poly[j][1] - poly[i][1]) * t])
    return out


def split4(poly, cx, cy, ang):
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            n1 = (math.cos(ang) * sx, math.sin(ang) * sx)
            o1 = cx * n1[0] + cy * n1[1]
            p = clip(poly, n1, o1)
            if len(p) < 3:
                continue
            n2 = (-math.sin(ang) * sy, math.cos(ang) * sy)
            o2 = cx * n2[0] + cy * n2[1]
            p = clip(p, n2, o2)
            if len(p) >= 3:
                parts.append(p)
    return parts


def load_dem():
    elev = np.load(os.path.join(CACHE, 'europe_z7.npy'), mmap_mode='r')
    with io.open(os.path.join(CACHE, 'europe_z7.json'), encoding='utf-8') as f:
        b = json.load(f)
    return elev, b


def sample(elev, b, lon, lat):
    gh, gw = elev.shape
    col = (lon - b['west']) / (b['east'] - b['west']) * (gw - 1)
    m = math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    mn = math.log(math.tan(math.pi / 4 + math.radians(b['north']) / 2))
    ms = math.log(math.tan(math.pi / 4 + math.radians(b['south']) / 2))
    row = (mn - m) / (mn - ms) * (gh - 1)
    c = int(round(col))
    r = int(round(row))
    if c < 0 or r < 0 or c >= gw or r >= gh:
        return 0.0
    return float(elev[r, c])


def slope_at(elev, b, lon, lat):
    d = 0.05
    zx = sample(elev, b, lon + d, lat) - sample(elev, b, lon - d, lat)
    zy = sample(elev, b, lon, lat + d) - sample(elev, b, lon, lat - d)
    return math.hypot(zx / (2 * d * 111320), zy / (2 * d * 111320))


def jitter(pt, cx, cy, amp, seed):
    h = (int(abs(cx * 31337 + cy * 7919)) + seed * 2654435761) % 1000003
    a = (h % 6283) / 1000.0
    k = 0.35 + ((h >> 7) % 1000) / 1000.0 * 0.65
    return [pt[0] + math.cos(a) * amp * k, pt[1] + math.sin(a) * amp * k]


def main():
    with io.open(os.path.join(V, 'l1_provinces_lod2.js'), encoding='utf-8') as f:
        t = f.read()
    lod2 = json.loads(t[t.index('{'):].rstrip().rstrip(';'))['provinces']

    elev, b = load_dem()

    out = []
    n_vert = 0
    for pv in lod2:
        cell = pv.get('cell') or []
        if len(cell) < 3:
            continue
        cx = sum(p[0] for p in cell) / len(cell)
        cy = sum(p[1] for p in cell) / len(cell)
        ang = stable_angle(cx, cy)
        for part in split4(cell, cx, cy, ang):
            xs = [p[0] for p in part]
            ys = [p[1] for p in part]
            size = max(max(xs) - min(xs), max(ys) - min(ys))
            pts = []
            for i, p in enumerate(part):
                sl = slope_at(elev, b, p[0], p[1])
                amp = size * (0.06 + 0.22 * min(1.0, sl / 0.30))
                pts.append(jitter(p, cx, cy, amp, i))
                n_vert += 1
            xs2 = [p[0] for p in pts]
            ys2 = [p[1] for p in pts]
            out.append(dict(
                cell=[[round(x, 4), round(y, 4)] for x, y in pts],
                pol=pv.get('pol'),
                bb=[round(min(xs2), 4), round(min(ys2), 4),
                    round(max(xs2), 4), round(max(ys2), 4)],
            ))

    doc = dict(note='全欧三级省格：二级省格斜切四分，顶点按 DEM 坡度扰动；纯几何细分，非史料',
               provinces=out)
    path = os.path.join(V, 'l1_provinces_lod3.js')
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_provinces_lod3.py 生成，勿手改\nwindow.L1_PROVINCES_LOD3 = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('三级省格 %d 个，顶点 %d，%.0f KB'
          % (len(out), n_vert, os.path.getsize(path) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
