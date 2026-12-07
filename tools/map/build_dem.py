# -*- coding: utf-8 -*-
"""下载托斯卡纳真实高程，生成 16 位高度图。

数据源：Mapzen/AWS Terrarium 高程瓦片（公开、无需密钥）
  https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png
编码：h = R*256 + G + B/256 - 32768（米）

产出：
  docs/大地图/toscana/terrain/heightmap.png        16 位灰度，单位米
  docs/大地图/toscana/terrain/heightmap_preview.png 供人看的晕渲预览
  docs/大地图/toscana/terrain/heightmap_meta.json   范围、分辨率、高程极值
"""
import io
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')
BOUNDS = dict(west=9.55, east=12.60, south=42.20, north=44.60)
ZOOM = 10
TILE = 256


def lonlat_to_pixel(lon, lat, zoom):
    n = TILE * (2 ** zoom)
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def fetch_tile(z, x, y, path):
    url = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % (z, x, y)
    for attempt in range(3):
        r = subprocess.run(['curl.exe', '-sL', '--max-time', '60', '-o', path, url],
                           capture_output=True)
        if r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 1000:
            return True
        time.sleep(1.5)
    return False


def main():
    os.makedirs(OUT, exist_ok=True)
    z = ZOOM
    x0, y0 = lonlat_to_pixel(BOUNDS['west'], BOUNDS['north'], z)
    x1, y1 = lonlat_to_pixel(BOUNDS['east'], BOUNDS['south'], z)

    tx0, ty0 = int(x0 // TILE), int(y0 // TILE)
    tx1, ty1 = int(x1 // TILE), int(y1 // TILE)
    cols, rows = tx1 - tx0 + 1, ty1 - ty0 + 1
    print('瓦片 %d x %d = %d 块（zoom %d）' % (cols, rows, cols * rows, z))

    canvas = np.zeros((rows * TILE, cols * TILE), dtype=np.float32)
    tmp = os.path.join(OUT, '_tile.png')
    for ty in range(rows):
        for tx in range(cols):
            if not fetch_tile(z, tx0 + tx, ty0 + ty, tmp):
                print('瓦片失败: %d/%d/%d' % (z, tx0 + tx, ty0 + ty))
                return 1
            img = Image.open(tmp).convert('RGB')
            arr = np.asarray(img, dtype=np.float32)
            elev = arr[..., 0] * 256.0 + arr[..., 1] + arr[..., 2] / 256.0 - 32768.0
            canvas[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE] = elev
        print('  行 %d/%d' % (ty + 1, rows))

    if os.path.exists(tmp):
        os.remove(tmp)

    # 裁到精确边界
    cx0 = int(round(x0 - tx0 * TILE))
    cy0 = int(round(y0 - ty0 * TILE))
    cx1 = int(round(x1 - tx0 * TILE))
    cy1 = int(round(y1 - ty0 * TILE))
    crop = canvas[cy0:cy1, cx0:cx1]
    print('裁切后 %d x %d 像素' % (crop.shape[1], crop.shape[0]))

    # 16 位高度图（米，负值截到 0）。要注意：存储范围与原始范围不同，meta 里两个都要写。
    raw_min = float(crop.min())
    raw_max = float(crop.max())
    hm = np.clip(crop, 0, 65535).astype(np.uint16)
    Image.fromarray(hm, mode='I;16').save(os.path.join(OUT, 'heightmap.png'))
    # 供 Blender 读取的 numpy 版本（避免在 Blender 里解析 16 位 PNG）
    np.save(os.path.join(OUT, 'heightmap.npy'), hm)

    # 晕渲预览
    gy, gx = np.gradient(crop)
    relief = -(gx * 3.0 + gy * 3.0)
    scale = np.percentile(np.abs(relief), 98) or 1.0
    relief = np.clip(relief / scale, -1, 1)
    base = (crop / max(1.0, crop.max())) * 0.7 + 0.25
    shade = np.clip(base * (1 + 0.55 * relief), 0, 1)
    preview = (shade * 255).astype(np.uint8)
    Image.fromarray(preview, 'L').save(os.path.join(OUT, 'heightmap_preview.png'))

    meta = dict(
        source='Mapzen/AWS Terrarium elevation tiles',
        license='公开数据，见 AWS Open Data / Mapzen terrain tiles 说明',
        zoom=z,
        bounds=BOUNDS,
        width=int(crop.shape[1]),
        height=int(crop.shape[0]),
        min_m=float(hm.min()),
        max_m=float(hm.max()),
        raw_min_m=raw_min,
        raw_max_m=raw_max,
        range_note='海底负高程在存储时截为 0；raw_* 是裁剪前范围，min_m/max_m 是实际存储范围',
        encoding='16-bit PNG，单位米',
        px_per_deg_lon=float(crop.shape[1] / (BOUNDS['east'] - BOUNDS['west'])),
        px_per_deg_lat=float(crop.shape[0] / (BOUNDS['north'] - BOUNDS['south'])),
    )
    with io.open(os.path.join(OUT, 'heightmap_meta.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    print('高程 %.0f–%.0f m' % (crop.min(), crop.max()))
    print('已输出 heightmap.png / heightmap_preview.png / heightmap_meta.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
