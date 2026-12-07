# -*- coding: utf-8 -*-
"""生成建筑用的可平铺贴图与法线：石材、陶瓦、木材。

全部程序化生成，不依赖外部素材，商业使用无授权问题。
产出 docs/大地图/toscana/terrain/mat_*.png 与 mat_*_n.png
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')
S = 512


def noise(seed, octaves=4, size=S):
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size), dtype=np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        gh = max(2, size >> (octaves - 1 - o))
        base = rng.random((gh, gh)).astype(np.float32)
        img = np.array(Image.fromarray((base * 255).astype(np.uint8), 'L')
                       .resize((size, size), Image.BICUBIC), dtype=np.float32) / 255.0
        out += img * amp
        total += amp
        amp *= 0.55
    return out / total


def normal_from_height(h, strength=2.2):
    gy, gx = np.gradient(h)
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln, ny / ln, nz / ln], axis=-1) * 0.5 + 0.5
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def stone_wall():
    """琢石墙：错缝砌块 + 灰缝 + 颗粒。"""
    hgt = np.zeros((S, S), dtype=np.float32)
    img = np.zeros((S, S, 3), dtype=np.float32)
    rng = np.random.default_rng(11)
    n = noise(12, 5)

    rows, cols = 8, 6
    bh, bw = S // rows, S // cols
    for r in range(rows):
        offset = (bw // 2) if r % 2 else 0
        for c in range(-1, cols + 1):
            x0 = c * bw + offset
            y0 = r * bh
            shade = 0.78 + rng.random() * 0.30
            base = np.array((168, 158, 142), dtype=np.float32) * shade
            x1, x2 = max(0, x0 + 2), min(S, x0 + bw - 2)
            y1, y2 = max(0, y0 + 2), min(S, y0 + bh - 2)
            if x2 <= x1 or y2 <= y1:
                continue
            img[y1:y2, x1:x2] = base
            hgt[y1:y2, x1:x2] = 1.0
            # 砌块边缘压暗
            img[y0:y0 + 2, max(0, x0):min(S, x0 + bw)] *= 0.55
            img[max(0, y0):min(S, y0 + bh), x0:x0 + 2] *= 0.55

    img *= (0.92 + 0.16 * n[..., None])
    hgt = hgt * 0.7 + n * 0.3
    return (np.clip(img / 255.0, 0, 1) * 255).astype(np.uint8), hgt


def roof_tiles():
    """陶瓦：一排排半圆筒瓦，横向搭接。"""
    img = np.zeros((S, S, 3), dtype=np.float32)
    hgt = np.zeros((S, S), dtype=np.float32)
    n = noise(21, 4)
    rng = np.random.default_rng(22)

    row_h = S // 8
    tile_w = S // 10
    for r in range(8):
        for c in range(10):
            x0, y0 = c * tile_w, r * row_h
            shade = 0.85 + rng.random() * 0.25
            base = np.array((176, 96, 68), dtype=np.float32) * shade
            for dy in range(row_h):
                t = dy / row_h
                v = 0.65 + 0.5 * np.sin(t * np.pi)      # 瓦面弧形
                for dx in range(tile_w):
                    x = x0 + dx
                    y = y0 + dy
                    if x >= S or y >= S:
                        continue
                    u = dx / tile_w
                    curve = 0.75 + 0.45 * np.sin(u * np.pi)
                    img[y, x] = np.clip(base * v * curve, 0, 255)
                    hgt[y, x] = np.sin(u * np.pi) * 0.8 + (1 - t) * 0.2
            # 瓦缝压暗
            x = x0
            if x < S:
                img[y0:min(S, y0 + row_h), x] *= 0.45

    img *= (0.94 + 0.12 * n[..., None])
    hgt = np.clip(hgt * 0.85 + n * 0.15, 0, 1)
    return (np.clip(img / 255.0, 0, 1) * 255).astype(np.uint8), hgt


def wood():
    """木材：竖向纹理 + 节疤。"""
    n = noise(31, 5)
    grain = np.sin(np.linspace(0, 40 * np.pi, S))[None, :]
    img = np.zeros((S, S, 3), dtype=np.float32)
    base = np.array((122, 88, 56), dtype=np.float32)
    v = 0.85 + 0.25 * np.tile(grain, (S, 1)) + 0.2 * (n - 0.5)
    for i in range(3):
        img[..., i] = base[i] * v
    hgt = 0.5 + 0.5 * np.tile(grain, (S, 1)) * 0.5 + (n - 0.5) * 0.4
    return (np.clip(img / 255.0, 0, 1) * 255).astype(np.uint8), np.clip(hgt, 0, 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (('stone', stone_wall), ('roof', roof_tiles), ('wood', wood)):
        color, height = fn()
        Image.fromarray(color, 'RGB').save(os.path.join(OUT, 'mat_%s.png' % name))
        Image.fromarray(normal_from_height(height), 'RGB').save(
            os.path.join(OUT, 'mat_%s_n.png' % name))
        print('已输出 mat_%s.png / mat_%s_n.png' % (name, name))
    return 0


if __name__ == '__main__':
    sys.exit(main())
