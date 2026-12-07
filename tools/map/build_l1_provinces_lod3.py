# -*- coding: utf-8 -*-
"""全欧三级省格：把二级省格四分，但用确定性斜切，避免"十字格"太规整。

每个二级省格按自身质心算一个稳定角度，用两条互相垂直的斜线切四份。
纯几何细分，不是史料。

产出 docs/大地图/审查器/l1_provinces_lod3.js
"""
import io
import json
import math
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')


def stable_angle(cx, cy):
    h = int(abs(cx * 10007 + cy * 13007)) % 1000003
    return (h % 360) * math.pi / 180.0


def clip(poly, normal, offset):
    out = []
    n = len(poly)
    d = [p[0] * normal[0] + p[1] * normal[1] - offset for p in poly]
    for i in range(n):
        j = (i + 1) % n
        if d[i] >= 0:
            out.append(poly[i])
        if (d[i] >= 0) != (d[j] >= 0):
            t = d[i] / (d[i] - d[j])
            out.append([poly[i][0] + (poly[j][0] - poly[i][0]) * t,
                        poly[i][1] + (poly[j][1] - poly[i][1]) * t])
    return out


def split4(poly, cx, cy, ang):
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            n1 = (math.cos(ang) * sx, math.sin(ang) * sx)
            o1 = cx * n1[0] + cy * n1[1]
            p = clip(poly, n1, o1)
            if len(p) < 3:
                continue
            n2 = (-math.sin(ang) * sy, math.cos(ang) * sy)
            o2 = cx * n2[0] + cy * n2[1]
            p = clip(p, n2, o2)
            if len(p) >= 3:
                parts.append(p)
    return parts


def main():
    with io.open(os.path.join(V, 'l1_provinces_lod2.js'), encoding='utf-8') as f:
        t = f.read()
    lod2 = json.loads(t[t.index('{'):].rstrip().rstrip(';'))['provinces']

    out = []
    for pv in lod2:
        cell = pv.get('cell') or []
        if len(cell) < 3:
            continue
        cx = sum(p[0] for p in cell) / len(cell)
        cy = sum(p[1] for p in cell) / len(cell)
        ang = stable_angle(cx, cy)
        for part in split4(cell, cx, cy, ang):
            xs = [p[0] for p in part]
            ys = [p[1] for p in part]
            out.append(dict(
                cell=[[round(x, 4), round(y, 4)] for x, y in part],
                pol=pv.get('pol'),
                bb=[round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)],
            ))

    doc = dict(note='全欧三级省格：二级省格按质心斜切四分，纯几何细分，不是史料',
               provinces=out)
    path = os.path.join(V, 'l1_provinces_lod3.js')
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_provinces_lod3.py 生成，勿手改\nwindow.L1_PROVINCES_LOD3 = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('三级省格 %d 个，%.0f KB' % (len(out), os.path.getsize(path) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
