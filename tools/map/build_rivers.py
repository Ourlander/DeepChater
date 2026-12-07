# -*- coding: utf-8 -*-
"""从 DEM 提取河流（priority-flood 填洼 + D8 汇流累积）。

不依赖外部河流数据。产出：
  docs/大地图/toscana/terrain/rivers.json
  docs/大地图/审查器/l2_rivers.js

为什么不导出「河」而是「汇流线段」：
  填洼后平台上追流容易断链，逐格导出「选中格 → 下游格」的线段更稳；
  渲染时把线段连起来就是连续的河网，地图尺度上也看不出是逐格拼的。

降采样 1/4：全分辨率 530 万格做 Python 循环太慢，1/4 后 33 万格，几秒完成。
"""
import heapq
import io
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TERRAIN = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')
OUT_JSON = os.path.join(TERRAIN, 'rivers.json')
OUT_JS = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l2_rivers.js')

STEP = 4
MIN_ACC = 600
MIN_SLOPE = 0.0
EPS_FILL = 0.01
DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def inv_merc(m):
    return 2 * math.degrees(math.atan(math.exp(m))) - 90


def fill_depressions(dem, land):
    """priority-flood：从海洋与图幅边界出发，把洼地抬到能流出的高度。"""
    gh, gw = dem.shape
    filled = dem.copy()
    visited = ~land
    heap = []

    def seed(j, i):
        if land[j, i] and not visited[j, i]:
            visited[j, i] = True
            heapq.heappush(heap, (float(filled[j, i]), j, i))

    sea = np.argwhere(~land)
    for j, i in sea:
        for dy, dx in DIRS:
            nj, ni = int(j) + dy, int(i) + dx
            if 0 <= nj < gh and 0 <= ni < gw:
                seed(nj, ni)
    for j in range(gh):
        seed(j, 0)
        seed(j, gw - 1)
    for i in range(gw):
        seed(0, i)
        seed(gh - 1, i)

    while heap:
        e, j, i = heapq.heappop(heap)
        for dy, dx in DIRS:
            nj, ni = j + dy, i + dx
            if not (0 <= nj < gh and 0 <= ni < gw) or visited[nj, ni]:
                continue
            visited[nj, ni] = True
            if filled[nj, ni] < e + EPS_FILL:
                filled[nj, ni] = e + EPS_FILL
            heapq.heappush(heap, (float(filled[nj, ni]), nj, ni))
    return filled


def main():
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)
    with io.open(os.path.join(TERRAIN, 'heightmap_meta.json'), encoding='utf-8') as f:
        b = json.load(f)['bounds']

    h, w = hm.shape
    gh, gw = h // STEP, w // STEP
    dem = hm[:gh * STEP, :gw * STEP].reshape(gh, STEP, gw, STEP).mean(axis=(1, 3))
    land = dem > 0.5
    dem = np.where(land, dem, -1.0)
    filled = fill_depressions(dem, land)

    best = np.full((gh, gw), -1, dtype=np.int8)
    bestv = np.full((gh, gw), -1.0, dtype=np.float32)
    for k, (dy, dx) in enumerate(DIRS):
        shifted = np.full((gh, gw), np.nan, dtype=np.float32)
        ys = slice(max(0, -dy), gh - max(0, dy))
        xs = slice(max(0, -dx), gw - max(0, dx))
        src_y = slice(max(0, dy), gh - max(0, -dy))
        src_x = slice(max(0, dx), gw - max(0, -dx))
        shifted[ys, xs] = filled[src_y, src_x]
        dist = 1.4142 if dy and dx else 1.0
        slope = np.where(np.isfinite(shifted), (filled - shifted) / dist, -1.0)
        upd = slope > bestv
        best[upd] = k
        bestv[upd] = slope[upd]
    flow = np.where(bestv > MIN_SLOPE, best, -1)

    flat = filled.ravel()
    fflow = flow.ravel()
    acc = np.ones(gh * gw, dtype=np.float64)
    ys = np.repeat(np.arange(gh), gw)
    xs = np.tile(np.arange(gw), gh)
    for idx in np.argsort(flat)[::-1]:
        if flat[idx] <= 0:
            break
        k = fflow[idx]
        if k < 0:
            continue
        dy, dx = DIRS[k]
        ny, nx = ys[idx] + dy, xs[idx] + dx
        if 0 <= ny < gh and 0 <= nx < gw:
            acc[ny * gw + nx] += acc[idx]
    acc = acc.reshape(gh, gw)

    sel = (acc >= MIN_ACC) & land
    mn, ms = merc(b['north']), merc(b['south'])

    def lonlat(j, i):
        lon = b['west'] + (i + 0.5) / gw * (b['east'] - b['west'])
        m = mn - (j + 0.5) / gh * (mn - ms)
        return round(lon, 5), round(inv_merc(m), 5)

    segs = []
    js, ks = np.where(sel)
    for j, i in zip(js, ks):
        k = flow[j, i]
        if k < 0:
            continue
        dy, dx = DIRS[k]
        nj, ni = j + dy, i + dx
        if not (0 <= nj < gh and 0 <= ni < gw) or not sel[nj, ni]:
            continue
        a = float(acc[j, i])
        segs.append(dict(
            a=[lonlat(j, i), lonlat(nj, ni)],
            order=int(min(3, 1 + math.floor(math.log2(max(a, 1) / MIN_ACC)))),
        ))

    segs.sort(key=lambda r: (r['a'][0][0], r['a'][0][1], r['a'][1][0], r['a'][1][1]))
    doc = dict(note='由 DEM 提取（priority-flood 填洼 + D8）；线段为「选中格 → 下游格」，'
                    '降采样 1/%d，阈值 %d 格' % (STEP, MIN_ACC),
               bounds=b, segments=segs)

    with io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False)
    with io.open(OUT_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_rivers.py 生成，勿手改\nwindow.L2_RIVERS = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')

    print('河流线段 %d 条，%.0f KB' % (len(segs), os.path.getsize(OUT_JS) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
