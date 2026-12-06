# -*- coding: utf-8 -*-
"""从高程数据生成地形本色贴图（给 3D 地形当材质）。

不再用 2D 地图当贴图——那张图里有道路、河流、标签，铺到 3D 上会重复且变形。
这里按高程与坡度直接上色：沙岸、草地、丘陵、山地、岩峰，再加细噪声。

产出 docs/大地图/toscana/terrain/terrain_color.png
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TERRAIN = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')

# 高程带（米）与颜色
BANDS = [
    (0, 12, (214, 202, 168)),      # 沙岸
    (12, 120, (162, 178, 116)),    # 低地草地
    (120, 400, (146, 164, 104)),   # 丘陵草坡
    (400, 800, (128, 140, 92)),    # 高地灌木
    (800, 1300, (120, 112, 88)),   # 山地
    (1300, 10000, (150, 146, 140)),  # 岩峰
]


def main():
    hm = np.load(os.path.join(TERRAIN, 'heightmap.npy')).astype(np.float32)
    h, w = hm.shape

    gy, gx = np.gradient(hm)
    slope = np.sqrt(gx * gx + gy * gy) / 100.0     # 每像素高差转成大致坡度
    slope = np.clip(slope, 0, 1)

    rgb = np.zeros((h, w, 3), dtype=np.float32)
    for lo, hi, color in BANDS:
        mask = (hm >= lo) & (hm < hi)
        rgb[mask] = color

    # 陡坡偏岩色
    rock = np.array((132, 124, 112), dtype=np.float32)
    a = np.clip((slope - 0.35) * 2.0, 0, 1)[..., None]
    rgb = rgb * (1 - a) + rock * a

    # 森林斑块：中低海拔 + 噪声阈值，深绿压暗
    rng0 = np.random.default_rng(7)
    fn = rng0.normal(0, 1, (h, w))
    for _ in range(4):
        fn = (fn + np.roll(fn, 1, 0) + np.roll(fn, 1, 1) +
              np.roll(fn, -1, 0) + np.roll(fn, -1, 1)) / 5.0
    fn = (fn - fn.min()) / (fn.max() - fn.min() + 1e-9)
    forest_ok = ((hm > 60) & (hm < 950)).astype(np.float32)
    fa = np.clip((fn - 0.50) * 3.0, 0, 1) * forest_ok * 0.55
    forest_rgb = np.array((64, 86, 54), dtype=np.float32)
    rgb = rgb * (1 - fa[..., None]) + forest_rgb * fa[..., None]

    # 细噪声
    rng = np.random.default_rng(1450)
    n = rng.normal(0, 1, (h, w))
    for _ in range(2):
        n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1) +
             np.roll(n, -1, 0) + np.roll(n, -1, 1)) / 5.0
    rgb = rgb * (1 + 0.05 * n[..., None])

    # 山体阴影（西北光）
    relief = -(gx * 2.5 + gy * 2.5)
    scale = np.percentile(np.abs(relief), 98) or 1.0
    relief = np.clip(relief / scale, -1, 1)
    rgb = rgb * (1 + 0.30 * relief[..., None])

    out = np.clip(rgb, 0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGB').save(os.path.join(TERRAIN, 'terrain_color.png'))
    print('已输出 terrain_color.png  %dx%d' % (w, h))
    return 0


if __name__ == '__main__':
    sys.exit(main())
