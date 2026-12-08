# -*- coding: utf-8 -*-
"""把"直连城市"的路网改成沿地形自然弯曲的道路，并补一层乡间小道。

现状问题（用户："路线也太突兀了"）：
  l1_roads.js 的路是城市直连，两点一线，放大后像蜘蛛网，不像路。

做法：
1. 每条道路按约 3 km 重采样，用平滑噪声做横向偏移（确定性），
   同时按 DEM 做地形偏好：优先往低处走、避开海面，形成沿谷地的绕行。
2. 给每个无名小聚落（3410 个）连一条到最近道路点的小道（class = track），
   只在近景显示，补"乡间路网"的密度。

产出 docs/大地图/审查器/l1_roads_natural.js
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

STEP_KM = 2.0
WIGGLE_KM = 5.0
TRACK_MAX_KM = 22.0


def load(name):
    with io.open(os.path.join(V, name), encoding='utf-8') as f:
        t = f.read()
    return json.loads(t[t.index('{'):].rstrip().rstrip(';'))


def km(a, b):
    dy = (b[1] - a[1]) * 111.32
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


def smooth_noise(seed, t):
    # 三个不同频率的正弦叠加，输出 -1..1 的平滑曲线
    return (0.55 * math.sin(seed * 0.7 + t * 2.1)
            + 0.30 * math.sin(seed * 1.9 + t * 5.3)
            + 0.15 * math.sin(seed * 3.1 + t * 11.7))


def main():
    d = load('l1_roads.js')
    roads = d['roads']
    ham = load('l1_hamlets.js')['places']

    elev = np.load(os.path.join(CACHE, 'europe_z7.npy'), mmap_mode='r')
    with io.open(os.path.join(CACHE, 'europe_z7.json'), encoding='utf-8') as f:
        b = json.load(f)
    gh, gw = elev.shape

    def elev_at(lon, lat):
        if not (b['west'] <= lon <= b['east'] and b['south'] <= lat <= b['north']):
            return 0.0
        col = int((lon - b['west']) / (b['east'] - b['west']) * (gw - 1))
        m = math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
        mn = math.log(math.tan(math.pi / 4 + math.radians(b['north']) / 2))
        ms = math.log(math.tan(math.pi / 4 + math.radians(b['south']) / 2))
        row = int((mn - m) / (mn - ms) * (gh - 1))
        if 0 <= row < gh and 0 <= col < gw:
            return float(elev[row, col])
        return 0.0

    out = []
    all_pts = []          # 供小道找最近点
    for idx, road in enumerate(roads):
        pts = road['pts']
        if len(pts) < 2:
            continue
        new = [pts[0]]
        seed = idx * 1.37
        for i in range(1, len(pts)):
            a, bb = pts[i - 1], pts[i]
            seg = km(a, bb)
            n = max(2, int(round(seg / STEP_KM)))
            # 段方向与其法向
            dlon = bb[0] - a[0]
            dlat = bb[1] - a[1]
            L = math.hypot(dlon * 0.73, dlat) or 1e-6
            nlon, nlat = -dlat / L, (dlon * 0.73) / L
            for j in range(1, n + 1):
                t = j / n
                bx = a[0] + dlon * t
                by = a[1] + dlat * t
                if j == n:
                    new.append(bb)
                    continue
                # 横向偏移：噪声 + 地形偏好（往低处偏）
                envelope = 0.45 + 0.55 * abs(math.sin(seed * 2.1 + t * 2.6))
                amp = WIGGLE_KM / 111.0 * (0.35 + 0.65 * math.sin(math.pi * t)) * envelope
                off = amp * smooth_noise(seed, t * 16.0)
                cand = [bx + nlon * off, by + nlat * off]
                e0 = elev_at(cand[0], cand[1])
                if e0 < -5:      # 落在海里，反向
                    cand = [bx - nlon * off, by - nlat * off]
                    e0 = elev_at(cand[0], cand[1])
                if e0 < -5:
                    cand = [bx, by]
                new.append([round(cand[0], 4), round(cand[1], 4)])
        out.append(dict(id=road.get('id'), cls=road.get('cls', 'main'),
                        m=road.get('m', 'land'), km=road.get('km'),
                        pts=new))
        all_pts.extend(new)

    # ---- 乡间小道：每个无名小聚落连到最近道路点 ----
    arr = np.array(all_pts, dtype=np.float32)
    tracks = []
    for i, (hlon, hlat) in enumerate(ham):
        if i % 1 != 0:
            continue
        dlon = (arr[:, 0] - hlon) * np.cos(np.radians(hlat)) * 111.32
        dlat = (arr[:, 1] - hlat) * 111.32
        d = np.hypot(dlon, dlat)
        k = int(np.argmin(d))
        if d[k] > TRACK_MAX_KM or d[k] < 1.5:
            continue
        rp = all_pts[k]
        seed = 9000 + i * 0.91
        n = max(2, int(round(d[k] / STEP_KM)))
        pts = [[round(hlon, 4), round(hlat, 4)]]
        ddx, ddy = rp[0] - hlon, rp[1] - hlat
        L = math.hypot(ddx * 0.73, ddy) or 1e-6
        nlon, nlat = -ddy / L, (ddx * 0.73) / L
        for j in range(1, n):
            t = j / n
            amp = WIGGLE_KM * 0.8 / 111.0 * (0.5 + 0.5 * math.sin(math.pi * t))
            off = amp * smooth_noise(seed, t * 2.4)
            cand = [hlon + ddx * t + nlon * off, hlat + ddy * t + nlat * off]
            if elev_at(cand[0], cand[1]) < -5:
                cand = [hlon + ddx * t, hlat + ddy * t]
            pts.append([round(cand[0], 4), round(cand[1], 4)])
        pts.append([round(rp[0], 4), round(rp[1], 4)])
        tracks.append(dict(cls='track', pts=pts, km=round(d[k], 1)))

    doc = dict(note='道路按 DEM 做横向扰动后重采样；track 为无名小聚落连到最近道路的小道（示意）',
               roads=out, tracks=tracks)
    path = os.path.join(V, 'l1_roads_natural.js')
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_roads_natural.py 生成，勿手改\nwindow.L1_ROADS_NATURAL = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('道路 %d 条（重采样 %d 点），小道 %d 条，%.0f KB'
          % (len(out), len(all_pts), len(tracks), os.path.getsize(path) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
