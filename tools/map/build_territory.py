# -*- coding: utf-8 -*-
"""生成地块光栅（parcel grid）与初始归属。

地块以地点为种子：每个陆地像素归属到最近的地点，一块地 = 一个地点的势力范围。
这是原型做法（Voronoi 近似）；正式版应换成真实县级边界，但数据结构不变。

产出 docs/大地图/state/parcels.png 与 parcels.json
"""
import importlib.util
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
STATE = os.path.join(ROOT, 'docs', '大地图', 'state')
GW, GH = 1200, 750
LAND = os.path.join(ROOT, 'tools', 'map', 'source', 'ne_50m_land.geojson')


def main():
    spec = importlib.util.spec_from_file_location(
        'bhp', os.path.join(ROOT, 'tools', 'map', 'build_historical_political.py'))
    bhp = importlib.util.module_from_spec(spec)
    sys.argv = ['bhp']
    spec.loader.exec_module(bhp)

    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(LAND, encoding='utf-8') as f:
        land = json.load(f)

    # 陆地遮罩
    mask = Image.new('L', (GW, GH), 0)
    dr = ImageDraw.Draw(mask)
    for feat in land['features']:
        for ring in bhp.rings(feat['geometry']):
            ring = bhp.unwrap(ring)
            pts = []
            for lon, lat in ring:
                x, y = bhp.px(lon, lat)
                pts.append((x / bhp.W * GW, y / bhp.H * GH))
            if len(pts) > 2:
                dr.polygon(pts, fill=255)
    land_mask = np.array(mask) > 0

    # 最近地点 -> 地块
    seeds = []
    for l in locs:
        x, y = bhp.px(l['lon'], l['lat'])
        seeds.append((x / bhp.W * GW, y / bhp.H * GH))
    seeds = np.array(seeds, dtype=np.float64)

    grid = np.zeros((GH, GW), dtype=np.uint8)
    yy, xx = np.mgrid[0:GH, 0:GW]
    chunk = 60
    for j0 in range(0, GH, chunk):
        j1 = min(GH, j0 + chunk)
        d = ((xx[j0:j1, :, None] - seeds[None, None, :, 0]) ** 2 +
             (yy[j0:j1, :, None] - seeds[None, None, :, 1]) ** 2)
        idx = np.argmin(d, axis=2).astype(np.int32) + 1
        grid[j0:j1] = idx.astype(np.uint8)

    grid[~land_mask] = 0

    parcels = []
    for i, l in enumerate(locs, start=1):
        parcels.append(dict(id=i, location=l['id'], polity=l['polity_id']))

    os.makedirs(STATE, exist_ok=True)
    Image.fromarray(grid, 'L').save(os.path.join(STATE, 'parcels.png'))
    doc = dict(
        note='地块光栅：像素值 = 地块 id，0 = 海/非陆地；地块以地点为种子（Voronoi 近似）',
        grid=[GH, GW],
        parcels=parcels,
    )
    with io.open(os.path.join(STATE, 'parcels.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('已输出 parcels.png / parcels.json：%d 个地块，陆地 %.1f%%'
          % (len(parcels), 100.0 * land_mask.mean()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
