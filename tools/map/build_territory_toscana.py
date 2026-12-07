# -*- coding: utf-8 -*-
"""托斯卡纳的县级地块（以 87 个地点为县）。

一级图的地块是"一个地点一块"的 172 块，托斯卡纳只占 7 块，玩家当领主看不出变化。
这里给托斯卡纳单独做一层：87 个县，变化颗粒度到村镇级。

产出 state/toscana/parcels.png 与 parcels.json
"""
import importlib.util
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
STATE = os.path.join(ROOT, 'docs', '大地图', 'state', 'toscana')
LAND = os.path.join(ROOT, 'tools', 'map', 'source', 'ne_50m_land.geojson')
GW, GH = 1200, 800


def main():
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)

    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(LAND, encoding='utf-8') as f:
        land = json.load(f)

    W, H = btm.WIDTH, btm.HEIGHT

    def to_grid(lon, lat):
        x, y = btm.to_px(lon, lat)
        return x / W * GW, y / H * GH

    mask = Image.new('L', (GW, GH), 0)
    dr = ImageDraw.Draw(mask)
    for feat in land['features']:
        for ring in btm._rings(feat['geometry']):
            if not btm._in_bounds(ring):
                continue
            pts = [to_grid(p[0], p[1]) for p in ring]
            if len(pts) > 2:
                dr.polygon(pts, fill=255)
    land_mask = np.array(mask) > 0

    seeds = np.array([to_grid(l['lon'], l['lat']) for l in locs], dtype=np.float64)
    grid = np.zeros((GH, GW), dtype=np.uint8)
    yy, xx = np.mgrid[0:GH, 0:GW]
    for j0 in range(0, GH, 50):
        j1 = min(GH, j0 + 50)
        d = ((xx[j0:j1, :, None] - seeds[None, None, :, 0]) ** 2 +
             (yy[j0:j1, :, None] - seeds[None, None, :, 1]) ** 2)
        grid[j0:j1] = (np.argmin(d, axis=2) + 1).astype(np.uint8)
    grid[~land_mask] = 0

    parcels = [dict(id=i, location=l['id'], name=l['name_zh'],
                    polity=l['polity_id'], province=l['province_id'])
               for i, l in enumerate(locs, start=1)]

    os.makedirs(STATE, exist_ok=True)
    Image.fromarray(grid, 'L').save(os.path.join(STATE, 'parcels.png'))
    doc = dict(note='托斯卡纳县级地块：87 个地点各成一块，像素值=地块 id，0=海',
               grid=[GH, GW], parcels=parcels)
    with io.open(os.path.join(STATE, 'parcels.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('已输出托斯卡纳地块：%d 块，陆地 %.1f%%' % (len(parcels), 100 * land_mask.mean()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
