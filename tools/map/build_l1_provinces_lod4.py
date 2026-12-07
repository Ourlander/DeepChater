# -*- coding: utf-8 -*-
"""四级领地：把三级省格再一分为二，近景领地数量翻倍（约 2.7 万格）。

用途：用户要求"城市领地数量增加"。近景（<180 km）画四级格细线，
配合三级格形成"省 → 县 → 乡"的层次感。

产出 docs/大地图/审查器/l1_provinces_lod4.js
"""
import io
import json
import math
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')


def clip(poly, normal, offset):
    out = []
    d = [p[0] * normal[0] + p[1] * normal[1] - offset for p in poly]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        if d[i] >= 0:
            out.append(poly[i])
        if (d[i] >= 0) != (d[j] >= 0):
            t = d[i] / (d[i] - d[j])
            out.append([poly[i][0] + (poly[j][0] - poly[i][0]) * t,
                        poly[i][1] + (poly[j][1] - poly[i][1]) * t])
    return out


def main():
    with io.open(os.path.join(V, 'l1_provinces_lod3.js'), encoding='utf-8') as f:
        t = f.read()
    lod3 = json.loads(t[t.index('{'):].rstrip().rstrip(';'))['provinces']

    out = []
    for pv in lod3:
        cell = pv.get('cell') or []
        if len(cell) < 3:
            continue
        cx = sum(p[0] for p in cell) / len(cell)
        cy = sum(p[1] for p in cell) / len(cell)
        h = int(abs(cx * 9137 + cy * 7919)) % 360
        ang = h * math.pi / 180.0
        nrm = (math.cos(ang), math.sin(ang))
        off = cx * nrm[0] + cy * nrm[1]
        for sign in (-1, 1):
            n2 = (nrm[0] * sign, nrm[1] * sign)
            p = clip(cell, n2, off * sign)
            if len(p) < 3:
                continue
            xs = [q[0] for q in p]
            ys = [q[1] for q in p]
            out.append(dict(cell=[[round(a, 4), round(b, 4)] for a, b in p],
                            pol=pv.get('pol'),
                            bb=[round(min(xs), 4), round(min(ys), 4),
                                round(max(xs), 4), round(max(ys), 4)]))

    doc = dict(note='四级领地：三级省格一分为二，纯几何细分，非史料', provinces=out)
    path = os.path.join(V, 'l1_provinces_lod4.js')
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_provinces_lod4.py 生成，勿手改\nwindow.L1_PROVINCES_LOD4 = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('四级领地 %d 个，%.1f MB' % (len(out), os.path.getsize(path) / 1024 / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
