# -*- coding: utf-8 -*-
"""增加野外地物：森林（示意）与湖沼（真实数据）。

森林为什么是"示意"：
  1450 年欧洲森林远比现代多，直接叠现代地表覆盖会给出错误印象；
  这里按"高程 + 坡度 + 距城距离 + 确定性噪声"推演一个 1450 可能的样子，
  图例里必须注明「示意林区，非实测」。

湖泊为什么是"真实"：
  Natural Earth 10m lakes 的矢量边界，只是现代湖岸，不是 1450 实况。

产出：
  docs/大地图/审查器/l1_lakes_10m.js    更多湖泊（约 10m 数据）
  docs/大地图/art/forest_1450.png       森林罩（LCC 网格，RGBA，半透明绿）
"""
import io
import json
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageFilter
import shapefile  # pyshp

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')
ART = os.path.join(ROOT, 'docs', '大地图', 'art')
NE = os.path.join(ROOT, 'tools', 'map', 'source', 'ne')
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')

W, H = 2048, 1536
A = 6378137.0
E = math.sqrt(1 - (6356752.314245 / A) ** 2)
LAT1, LAT2, LAT0, LON0 = 35.0, 65.0, 50.0, 15.0
BASE_W, BASE_H = 3200, 2000


def t_fn(phi):
    return np.tan(np.pi / 4 - phi / 2) / np.power(
        (1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2)


def m_fn(phi):
    return np.cos(phi) / np.sqrt(1 - E * E * np.sin(phi) ** 2)


def build_lakes():
    with zipfile.ZipFile(os.path.join(NE, 'ne_10m_lakes.zip')) as z:
        for name in z.namelist():
            if name.endswith(('.shp', '.dbf', '.shx')):
                z.extract(name, NE)
    r = shapefile.Reader(os.path.join(NE, 'ne_10m_lakes.shp'), encoding='utf-8')
    with io.open(META, encoding='utf-8') as f:
        b = json.load(f)['bounds']
    lakes = []
    for sr in r.iterShapeRecords():
        pts = sr.shape.points
        if not pts:
            continue
        lon = sum(p[0] for p in pts) / len(pts)
        lat = sum(p[1] for p in pts) / len(pts)
        if not (b['west'] <= lon <= b['east'] and b['south'] <= lat <= b['north']):
            continue
        rings = []
        start = 0
        # pyshp 把多段拆在 parts 里
        parts = list(sr.shape.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            ring = [[round(p[0], 4), round(p[1], 4)] for p in pts[parts[i]:parts[i + 1]]]
            if len(ring) >= 3:
                rings.append(ring)
        if rings:
            lakes.append(dict(n=(sr.record.as_dict().get('name') or ''), rings=rings))
    out = dict(note='Natural Earth 10m 湖泊（现代湖岸，非 1450 实况）', lakes=lakes)
    path = os.path.join(V, 'l1_lakes_10m.js')
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_wild_detail.py 生成，勿手改\nwindow.L1_LAKES10 = ')
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('湖泊 %d 个，%.0f KB' % (len(lakes), os.path.getsize(path) / 1024))


def build_forest():
    elev = np.load(os.path.join(CACHE, 'europe_z7.npy'), mmap_mode='r')
    with io.open(os.path.join(CACHE, 'europe_z7.json'), encoding='utf-8') as f:
        b = json.load(f)
    with io.open(META, encoding='utf-8') as f:
        mb = json.load(f)['bounds']
    with io.open(os.path.join(V, 'l1_cities.js'), encoding='utf-8') as f:
        t = f.read()
    cities = json.loads(t[t.index('{'):].rstrip().rstrip(';'))['cities']

    l1, l2 = math.radians(LAT1), math.radians(LAT2)
    l0, lon0 = math.radians(LAT0), math.radians(LON0)
    n = (math.log(m_fn(l1)) - math.log(m_fn(l2))) / (math.log(t_fn(l1)) - math.log(t_fn(l2)))
    F = m_fn(l1) / math.pow(float(t_fn(l1)), n)
    rho0 = A * F * math.pow(float(t_fn(l0)), n)

    def fwd(lon, lat):
        th = n * math.radians(lon - LON0)
        rho = A * F * math.pow(float(t_fn(math.radians(lat))), n)
        return rho * math.sin(th), rho0 - rho * math.cos(th)

    cs = [fwd(mb['west'], mb['south']), fwd(mb['east'], mb['north']),
          fwd(mb['west'], mb['north']), fwd(mb['east'], mb['south'])]
    X0 = min(c[0] for c in cs); X1 = max(c[0] for c in cs)
    Y0 = min(c[1] for c in cs); Y1 = max(c[1] for c in cs)
    S = min(BASE_W / (X1 - X0), BASE_H / (Y1 - Y0))
    OX = (BASE_W - (X1 - X0) * S) / 2
    OY = (BASE_H - (Y1 - Y0) * S) / 2

    px = (np.arange(W) + 0.5) / W * BASE_W
    py = (np.arange(H) + 0.5) / H * BASE_H
    XX = (px - OX) / S + X0
    YY = (BASE_H - py - OY) / S + Y0
    XXg, YYg = np.meshgrid(XX, YY)

    rho = np.sqrt(XXg ** 2 + (rho0 - YYg) ** 2)
    th = np.arctan2(XXg, rho0 - YYg)
    lon = np.degrees(lon0 + th / n)
    tt = np.power(rho / (A * F), 1.0 / n)
    phi = np.pi / 2 - 2 * np.arctan(tt)
    for _ in range(8):
        phi = np.pi / 2 - 2 * np.arctan(
            tt * np.power((1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2))
    lat = np.degrees(phi)

    gh, gw = elev.shape
    mn = math.log(math.tan(math.pi / 4 + math.radians(b['north']) / 2))
    ms = math.log(math.tan(math.pi / 4 + math.radians(b['south']) / 2))
    col = np.clip(((lon - b['west']) / (b['east'] - b['west']) * (gw - 1)), 0, gw - 1)
    mrow = np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    row = np.clip((mn - mrow) / (mn - ms) * (gh - 1), 0, gh - 1)
    z = elev[np.round(row).astype(np.int32), np.round(col).astype(np.int32)].astype(np.float32)

    # 坡度
    gy, gx = np.gradient(np.array(elev, dtype=np.float32).reshape(gh, gw))
    cell_m = 111320.0 * (b['east'] - b['west']) / gw
    slope = np.hypot(gx, gy) / cell_m
    sx = np.clip(((gx / cell_m)[np.round(row).astype(np.int32), np.round(col).astype(np.int32)]), -9, 9)
    sy = np.clip(((gy / cell_m)[np.round(row).astype(np.int32), np.round(col).astype(np.int32)]), -9, 9)
    slope = np.hypot(sx, sy)

    # 距城距离（最近城市，度）
    dist = np.full((H, W), 9.9, dtype=np.float32)
    for c in cities:
        d = np.hypot((lon - c['lon']) * 0.73, lat - c['lat'])
        np.minimum(dist, d, out=dist)

    # 分形噪声：两三层叠加，让林地成片而不是一片均匀
    rng = np.random.default_rng(20261208)
    def octave(size, blur):
        a = np.array(Image.fromarray((rng.random((H, W)) * 255).astype(np.uint8))
                     .filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
        return a
    noise = np.clip(1.0 * octave(0, 9) + 0.55 * octave(0, 4) + 0.3 * octave(0, 1.6), 0, 1)
    noise = (noise - noise.min()) / max(1e-6, (noise.max() - noise.min()))

    land = z > -5
    # 权重：中海拔、高坡度、离城远 → 更像林地；雪线以上不提
    w = (0.30 * np.clip((z - 80) / 700.0, 0, 1)
         + 0.22 * np.clip(dist / 1.0, 0, 1)
         + 0.18 * np.clip(slope / 0.25, 0, 1)
         + 0.85 * noise
         - 0.45 * np.clip((z - 1500) / 900.0, 0, 1))
    forest = np.clip((w - 0.62) / 0.26, 0, 1)
    forest = forest ** 0.8
    forest[~land] = 0

    alpha = (forest * 120).astype(np.uint8)
    rgb = np.zeros((H, W, 3), dtype=np.uint8)
    rgb[:, :, 0] = 28
    rgb[:, :, 1] = 58
    rgb[:, :, 2] = 30
    img = np.dstack([rgb, alpha])
    os.makedirs(ART, exist_ok=True)
    Image.fromarray(img, 'RGBA').save(os.path.join(ART, 'forest_1450.png'))
    print('森林罩 %d×%d，覆盖率 %.1f%%'
          % (W, H, 100.0 * (forest > 0.15).mean()))


def main():
    build_lakes()
    build_forest()
    return 0


if __name__ == '__main__':
    sys.exit(main())
