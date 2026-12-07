# -*- coding: utf-8 -*-
"""验证增量重绘：正确性（与全量重画逐像素一致）+ 性能对比。

用法：python tools/map/bench_state_redraw.py
"""
import importlib.util
import io
import json
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from state_renderer import StateRenderer  # noqa: E402

T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
STATE = os.path.join(ROOT, 'docs', '大地图', 'state', 'toscana')


def main():
    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)

    pal = {k: tuple(v) for k, v in btm.POLITY_COLOR.items()}
    pal['pol_player'] = (150, 40, 40)

    with io.open(os.path.join(STATE, 'parcels.json'), encoding='utf-8') as f:
        parcels = json.load(f)['parcels']
    by_loc = {p['location']: p['id'] for p in parcels}

    base = os.path.join(T, 'art', 'toscana_1450_clean.png')
    t0 = time.time()
    r = StateRenderer(STATE, base, pal)
    init = time.time() - t0

    # 全量重画耗时
    t0 = time.time()
    for _ in range(3):
        r.full_rebuild()
    full_ms = (time.time() - t0) / 3 * 1000

    # 逐个改县：测单次增量耗时，并校验与全量一致
    changes = ['loc_vo_volterra', 'loc_vo_pomarance', 'loc_vo_peccioli', 'loc_vo_lari']
    times = []
    mismatches = 0
    for loc in changes:
        pid = by_loc[loc]
        t0 = time.time()
        r.apply_and_draw(pid, 'pol_player')
        times.append((time.time() - t0) * 1000)
        ref = r.full_rebuild()
        diff = int(np.abs(r.canvas.astype(np.int16) - ref.astype(np.int16)).max())
        if diff != 0:
            mismatches += 1
        print('  改 %-18s 增量 %6.1f ms，与全量最大像素差 %d' % (loc, times[-1], diff))

    # 再改回去，验证"变回原状"也能正确处理
    t0 = time.time()
    r.apply_and_draw(by_loc['loc_vo_volterra'], 'pol_firenze')
    back_ms = (time.time() - t0) * 1000
    ref = r.full_rebuild()
    diff_back = int(np.abs(r.canvas.astype(np.int16) - ref.astype(np.int16)).max())

    print()
    print('初始化            %7.1f ms' % (init * 1000))
    print('全量重画          %7.1f ms' % full_ms)
    print('增量（单县，均值）%7.1f ms' % (sum(times) / len(times)))
    print('增量（改回原状）  %7.1f ms' % back_ms)
    print('加速比            %7.1f ×' % (full_ms / (sum(times) / len(times))))
    print()
    ok = mismatches == 0 and diff_back == 0
    print('一致性：%s' % ('通过（增量结果与全量逐像素一致）' if ok else '失败'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
