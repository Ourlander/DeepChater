# -*- coding: utf-8 -*-
"""生成地形分层材质：权重图（splat）+ 4 张平铺细节贴图 + 合成地表颜色。

给 Unity：用 splat 的 RGBA 通道在 4 层细节贴图之间混合。
给 Blender：直接用合成好的 terrain_color.png。

产出（docs/大地图/toscana/terrain/）：
  splat.png             RGBA = 草地 / 岩石 / 泥土 / 沙
  detail_grass.png 等    512×512 可平铺
  terrain_color.png      合成后的地表颜色（覆盖旧版）
"""
import io
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain')

DETAIL = 512


def smooth_noise(h, w, seed, octaves=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        gh, gw = max(2, h >> (octaves - 1 - o)), max(2, w >> (octaves - 1 - o))
        base = rng.random((gh, gw)).astype(np.float32)
        img = np.array(Image.fromarray((base * 255).astype(np.uint8), 'L')
                       .resize((w, h), Image.BICUBIC), dtype=np.float32) / 255.0
        out += img * amp
        total += amp
        amp *= 0.55
    return out / total


def make_detail(base_rgb, seed, grain=0.18, tint=0.10):
    n1 = smooth_noise(DETAIL, DETAIL, seed, 5)
    n2 = smooth_noise(DETAIL, DETAIL, seed + 1, 2)
    rgb = np.zeros((DETAIL, DETAIL, 3), dtype=np.float32)
    for i in range(3):
        rgb[..., i] = base_rgb[i] / 255.0
    v = (n1 - 0.5) * grain + (n2 - 0.5) * tint
    rgb = np.clip(rgb * (1.0 + v[..., None]), 0, 1)
    return (rgb * 255).astype(np.uint8)


def main():
    hm = np.load(os.path.join(T, 'heightmap.npy')).astype(np.float32)
    h, w = hm.shape

    gy, gx = np.gradient(hm)
    slope = np.clip(np.sqrt(gx * gx + gy * gy) / 55.0, 0, 1)

    sand = np.clip((18.0 - hm) / 18.0, 0, 1) * np.clip(1.0 - slope * 2.0, 0, 1)
    rock = np.clip((hm - 1050.0) / 450.0, 0, 1) + np.clip((slope - 0.42) * 2.2, 0, 1)
    rock = np.clip(rock, 0, 1)
    dirt = np.clip((slope - 0.18) * 1.8, 0, 1) * (1.0 - rock)
    grass = np.clip(1.0 - sand - rock - dirt, 0, 1)

    # 抖动用噪声，边界不要一刀切
    dith = (smooth_noise(h, w, 21, 4) - 0.5) * 0.22
    grass = np.clip(grass + dith, 0, 1)
    dirt = np.clip(dirt - dith * 0.5, 0, 1)
    total = grass + rock + dirt + sand + 1e-6
    grass, rock, dirt, sand = (x / total for x in (grass, rock, dirt, sand))

    splat = np.stack([grass, rock, dirt, sand], axis=-1)
    Image.fromarray((splat * 255).astype(np.uint8), 'RGBA').save(
        os.path.join(T, 'splat.png'))

    details = {
        'grass': make_detail((116, 138, 84), 101, 0.20),
        'rock': make_detail((138, 132, 122), 202, 0.28, 0.14),
        'dirt': make_detail((132, 108, 78), 303, 0.22),
        'sand': make_detail((208, 194, 156), 404, 0.14),
    }
    for name, arr in details.items():
        Image.fromarray(arr, 'RGB').save(os.path.join(T, 'detail_%s.png' % name))

    # 合成：半分辨率烘焙后放大，省内存。
    # TILE_SCALE 把细节贴图放大后再平铺——1:1 平铺时噪声太密，远看像满屏颗粒。
    scale = 2
    TILE_SCALE = 4
    ch, cw = h // scale, w // scale
    yy, xx = np.mgrid[0:ch, 0:cw]
    sy = (yy * scale // TILE_SCALE) % DETAIL
    sx = (xx * scale // TILE_SCALE) % DETAIL
    out = np.zeros((ch, cw, 3), dtype=np.float32)
    sw = [splat[:ch * scale:scale, :cw * scale:scale, i][..., None] for i in range(4)]
    for i, name in enumerate(('grass', 'rock', 'dirt', 'sand')):
        tex = details[name][sy, sx].astype(np.float32) / 255.0
        out += tex * sw[i]
    out = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    img = Image.fromarray(out, 'RGB').resize((w, h), Image.BILINEAR)
    from PIL import ImageFilter
    img = img.filter(ImageFilter.GaussianBlur(1.6))
    img.save(os.path.join(T, 'terrain_color.png'))

    print('splat + 4 张细节贴图 + 合成地表已输出')
    print('权重均值：草 %.2f 岩 %.2f 泥 %.2f 沙 %.2f' % tuple(
        float(x.mean()) for x in (grass, rock, dirt, sand)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
