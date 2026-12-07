# -*- coding: utf-8 -*-
"""校验河流数据：线段数量、端点是否在图幅内、等级是否合法、无 NaN。

用法：python tools/map/check_rivers.py
"""
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RIVERS = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'rivers.json')


def main():
    if not os.path.exists(RIVERS):
        print('缺少 rivers.json，请先运行 build_rivers.py')
        return 1
    with io.open(RIVERS, encoding='utf-8') as f:
        doc = json.load(f)
    segs = doc['segments']
    b = doc['bounds']
    errors = []

    if len(segs) < 500:
        errors.append('线段过少（%d），可能阈值过高或提取失败' % len(segs))

    bad_bounds = 0
    bad_order = 0
    zero_len = 0
    for s in segs:
        a, c = s['a']
        for lon, lat in (a, c):
            if not (math.isfinite(lon) and math.isfinite(lat)):
                errors.append('出现 NaN 坐标')
                break
            if not (b['west'] <= lon <= b['east'] and b['south'] <= lat <= b['north']):
                bad_bounds += 1
        if s['order'] not in (1, 2, 3):
            bad_order += 1
        if abs(a[0] - c[0]) + abs(a[1] - c[1]) < 1e-9:
            zero_len += 1

    if bad_bounds:
        errors.append('%d 个端点超出图幅' % bad_bounds)
    if bad_order:
        errors.append('%d 条线段等级非法（应为 1–3）' % bad_order)
    if zero_len:
        errors.append('%d 条线段长度为零' % zero_len)

    counts = {lv: sum(1 for s in segs if s['order'] == lv) for lv in (1, 2, 3)}
    print('河流线段 %d（一级 %d / 二级 %d / 三级 %d）'
          % (len(segs), counts[1], counts[2], counts[3]))
    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors[:8]:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
