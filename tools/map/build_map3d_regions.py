# -*- coding: utf-8 -*-
"""把高精度区域 DEM 打包成 3D 用的细网格数据（按视距切换）。

每个区域输出：
  rect  在一级底图里的归一化矩形（0..1），用于把细网格放到正确位置
  w,h   网格尺寸
  data  8 位高度，base64
  km    视野小于该值时启用

产出 docs/大地图/审查器/map3d_regions.js
"""
import base64
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = r'F:\文艺复兴游戏开发'
CACHE = os.path.join(ROOT, 'tools', 'map', 'source', 'dem_cache')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'map3d_regions.js')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')

BASE_W, BASE_H = 3200, 2000
A = 6378137.0
E = math.sqrt(1 - (6356752.314245 / A) ** 2)
LAT1, LAT2, LAT0, LON0 = 35.0, 65.0, 50.0, 15.0

REGIONS = [
    ('italy', 'italy_z9', 520, 1400),
    ('lazio', 'lazio_z11', 320, 1200),
    ('flanders', 'flanders_z11', 320, 1200),
]


def t_fn(phi):
    return np.tan(np.pi / 4 - phi / 2) / np.power(
        (1 - E * np.sin(phi)) / (1 + E * np.sin(phi)), E / 2)


def m_fn(phi):
    return np.cos(phi) / np.sqrt(1 - E * E * np.sin(phi) ** 2)


def main():
    with io.open(META, encoding='utf-8') as f:
        mb = json.load(f)['bounds']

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
    FX0 = min(c[0] for c in cs); FX1 = max(c[0] for c in cs)
    FY0 = min(c[1] for c in cs); FY1 = max(c[1] for c in cs)
    S = min(BASE_W / (FX1 - FX0), BASE_H / (FY1 - FY0))
    OX = (BASE_W - (FX1 - FX0) * S) / 2
    OY = (BASE_H - (FY1 - FY0) * S) / 2

    out = []
    for name, dem, km, target_w in REGIONS:
        elev = np.load(os.path.join(CACHE, dem + '.npy'), mmap_mode='r')
        with io.open(os.path.join(CACHE, dem + '.json'), encoding='utf-8') as f:
            b = json.load(f)

        z = np.array(elev, dtype=np.float32)
        z = np.where(z < -200, -200, z)
        hgt = np.clip((z + 200) / 3200.0 * 255.0, 0, 255).astype(np.uint8)

        im = Image.fromarray(hgt, 'L')
        w = min(target_w, im.width)
        h = max(1, int(round(im.height * w / im.width)))
        im = im.resize((w, h), Image.BILINEAR)
        arr = np.array(im, dtype=np.uint8)

        rc = [fwd(b['west'], b['south']), fwd(b['east'], b['north']),
              fwd(b['west'], b['north']), fwd(b['east'], b['south'])]
        RX0 = min(c[0] for c in rc); RX1 = max(c[0] for c in rc)
        RY0 = min(c[1] for c in rc); RY1 = max(c[1] for c in rc)
        f0 = [(RX0 - FX0) * S + OX, (FY1 - RY1) * S + OY]
        f1 = [(RX1 - FX0) * S + OX, (FY1 - RY0) * S + OY]
        rect = [round(f0[0] / BASE_W, 5), round(f0[1] / BASE_H, 5),
                round(f1[0] / BASE_W, 5), round(f1[1] / BASE_H, 5)]

        out.append(dict(name=name, km=km, rect=rect, w=w, h=h,
                        data=base64.b64encode(arr.tobytes()).decode('ascii')))
        print('%-9s %4d×%-4d  rect=%s' % (name, w, h, rect))

    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_map3d_regions.py 生成，勿手改\n')
        f.write('window.MAP3D_REGIONS = ')
        json.dump(dict(regions=out), f, ensure_ascii=False)
        f.write(';\n')
    print('%.1f MB' % (os.path.getsize(OUT) / 1024 / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
