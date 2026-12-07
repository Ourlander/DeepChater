# -*- coding: utf-8 -*-
"""生成可平铺的纸张颗粒纹理（给一级地图当底纹，降低纯色块的塑料感）。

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
    # 多尺度噪声叠加，接近纸纤维的粗粝感
    fine = rng.normal(0, 22, (SIZE, SIZE))
    coarse = rng.normal(0, 14, (SIZE // 4, SIZE // 4))
    coarse = np.array(Image.fromarray(((coarse - coarse.min()) /
                                       (np.ptp(coarse) or 1) * 255).astype(np.uint8))
                      .resize((SIZE, SIZE), Image.BICUBIC), dtype=np.float32)
    coarse = (coarse - 128.0) * 0.6
    v = fine + coarse
    v = np.clip(128 + v, 0, 255)

    rgb = np.stack([v * 0.98, v * 0.96, v * 0.90], axis=2).astype(np.uint8)
    alpha = np.full((SIZE, SIZE), 26, dtype=np.uint8)   # 很淡，只提供质感
    img = np.dstack([rgb, alpha[..., None]])
    Image.fromarray(img, 'RGBA').save(OUT)
    print('已输出 paper_grain.png，%d×%d' % (SIZE, SIZE))
    return 0


if __name__ == '__main__':
    sys.exit(main())
