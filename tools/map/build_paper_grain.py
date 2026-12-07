# -*- coding: utf-8 -*-
"""生成可平铺的无缝纸张颗粒纹理。

之前用随机噪声直接平铺，256px 的接缝在图上表现为一张方格网——
这就是"去掉格子"要解决的。改用频域合成的周期噪声，天然无缝。

产出 docs/大地图/审查器/paper_grain.png（256×256，带 alpha）
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'paper_grain.png')
SIZE = 256
SEED = 20261207


def main():
    rng = np.random.default_rng(SEED)
    white = rng.normal(size=(SIZE, SIZE))
    spec = np.fft.fft2(white)

    fy = np.fft.fftfreq(SIZE)[:, None]
    fx = np.fft.fftfreq(SIZE)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    spec = spec / np.power(f, 0.85)          # 1/f 风格，接近纸纤维
    noise = np.real(np.fft.ifft2(spec))
    noise = (noise - noise.min()) / (np.ptp(noise) or 1.0)

    v = 128 + (noise - 0.5) * 46
    v = np.clip(v, 0, 255)
    rgb = np.stack([v * 0.99, v * 0.97, v * 0.91], axis=2).astype(np.uint8)
    alpha = np.full((SIZE, SIZE), 22, dtype=np.uint8)
    Image.fromarray(np.dstack([rgb, alpha[..., None]]), 'RGBA').save(OUT)
    print('已输出无缝 paper_grain.png，%d×%d' % (SIZE, SIZE))
    return 0


if __name__ == '__main__':
    sys.exit(main())
