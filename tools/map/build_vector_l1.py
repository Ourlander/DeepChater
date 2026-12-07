# -*- coding: utf-8 -*-
"""导出一级地图的矢量数据，供审查器在放大时绘制真实边界。

位图放大只会变糊。这里把每个政体的多边形简化后导出成 JSON，
审查器用 canvas 按 LCC 投影绘制，放大不会失真。

产出 docs/大地图/审查器/vector_l1.json
"""
import importlib.util
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
HIST = os.path.join(ROOT, 'tools', 'map', 'source', 'historical')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'vector_l1.json')

# 简化容差（度）。0.02 约 2 km，肉眼几乎看不出，但点数减少一个数量级
EPS = 0.02


def rdp(points, eps):
    """Douglas–Peucker 简化。"""
    if len(points) < 3:
        return points
    x0, y0 = points[0]
    x1, y1 = points[-1]
    dx, dy = x1 - x0, y1 - y0
    norm = math.hypot(dx, dy)
    if norm < 1e-12:
        # 闭合环起终点重合时基准线退化，改用「到首点的距离」挑最远点
        best_i, best_d = -1, 0.0
        for i in range(1, len(points) - 1):
            d = math.hypot(points[i][0] - x0, points[i][1] - y0)
            if d > best_d:
                best_i, best_d = i, d
        if best_i < 0 or best_d <= eps:
            return [points[0], points[-1]]
    else:
        best_i, best_d = -1, 0.0
        for i in range(1, len(points) - 1):
            px, py = points[i]
            d = abs(dy * px - dx * py + x1 * y0 - y1 * x0) / norm
            if d > best_d:
                best_i, best_d = i, d
        if best_d <= eps:
            return [points[0], points[-1]]
        left = rdp(points[:best_i + 1], eps)
        right = rdp(points[best_i:], eps)
        return left[:-1] + right
    return [points[0], points[-1]]


def rings_of(geom):
    if geom['type'] == 'Polygon':
        for r in geom['coordinates']:
            yield r
    elif geom['type'] == 'MultiPolygon':
        for poly in geom['coordinates']:
            for r in poly:
                yield r


def main():
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        polities = json.load(f)
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(DATA, 'polity_sources.json'), encoding='utf-8') as f:
        sources = json.load(f)['polities']

    # 与出图一致的配色：黄金角均分
    pal = {}
    n = len(polities)
    for i, p in enumerate(polities):
        h = (i * 0.618) % 1.0
        s = 0.55 + (i % 3) * 0.10
        v = 0.80 + (i % 4) * 0.05
        # hsv -> rgb
        c = v * s
        x = c * (1 - abs((h * 6) % 2 - 1))
        m = v - c
        seg = int(h * 6) % 6
        r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][seg]
        pal[p['id']] = [int((r + m) * 255), int((g + m) * 255), int((b + m) * 255)]

    # 数据源几何
    lindat = {}
    lpath = os.path.join(HIST, 'lindat_political_1500.geojson')
    if os.path.exists(lpath):
        with io.open(lpath, encoding='utf-8') as f:
            doc = json.load(f)
        for feat in doc['features']:
            props = feat['properties']
            geom = feat['geometry']

            def conv(c):
                if isinstance(c[0], (int, float)):
                    return [c[0] / 111319.49079327358,
                            math.degrees(2 * math.atan(math.exp(c[1] / 6378137.0)) - math.pi / 2)]
                return [conv(v) for v in c]
            geom = {'type': geom['type'], 'coordinates': conv(geom['coordinates'])}
            for key in ('L3', 'L4'):
                nm = str(props.get(key) or '').strip()
                if nm:
                    lindat.setdefault(nm, []).append(geom)

    hb = {}
    for year in (1400, 1492):
        p = os.path.join(HIST, 'world_%d.geojson' % year)
        if not os.path.exists(p):
            continue
        with io.open(p, encoding='utf-8') as f:
            doc = json.load(f)
        for feat in doc['features']:
            nm = str(feat['properties'].get('NAME') or '')
            hb.setdefault((year, nm), []).append(feat['geometry'])

    # 与出图脚本一致的地名映射
    spec = importlib.util.spec_from_file_location(
        'bhp', os.path.join(ROOT, 'tools', 'map', 'build_historical_political.py'))
    bhp = importlib.util.module_from_spec(spec)
    sys.argv = ['bhp']
    spec.loader.exec_module(bhp)

    out_pol = []
    for p in polities:
        pid = p['id']
        geoms = []
        for nm in bhp.LINDAT_MAP.get(pid, []):
            geoms.extend(lindat.get(nm, []))
        if not geoms:
            for (nm, year) in bhp.NAME_MAP.get(pid, []):
                geoms.extend(hb.get((year, nm), []))
        if not geoms:
            continue

        rings = []
        for g in geoms:
            for ring in rings_of(g):
                if len(ring) < 3:
                    continue
                pts = [(pt[0], pt[1]) for pt in ring]
                closed = len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-9
                if closed:
                    pts = pts[:-1]
                simp = rdp(pts, EPS)
                if closed and len(simp) >= 3:
                    simp = simp + [simp[0]]
                if len(simp) >= 3:
                    rings.append([[round(x, 4), round(y, 4)] for x, y in simp])
        if not rings:
            continue
        own = [l for l in locs if l['polity_id'] == pid]
        cap = p.get('capital_id')
        cap_loc = next((l for l in locs if l['id'] == cap), None)
        out_pol.append(dict(
            id=pid, name=p['name_zh'], color=pal.get(pid, [150, 150, 150]),
            approx=sources.get(pid, {}).get('boundary') != 'historical',
            rings=rings,
            label=[round(sum(l['lon'] for l in own) / len(own), 4),
                   round(sum(l['lat'] for l in own) / len(own), 4)] if own else None,
            capital=[round(cap_loc['lon'], 4), round(cap_loc['lat'], 4)] if cap_loc else None,
            n=len(own),
        ))

    doc = dict(
        note='一级地图矢量边界，供审查器放大时绘制；坐标 WGS84，投影在浏览器端按 LCC 计算',
        bounds=dict(west=-12, south=24, east=48, north=72),
        lcc=dict(lat1=35, lat2=65, lat0=50, lon0=15),
        polities=out_pol,
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    # 同时写一份 JS：审查器用 file:// 打开时无法 fetch 本地 json
    with io.open(os.path.join(ROOT, 'docs', '大地图', '审查器', 'vector_l1.js'), 'w',
                 encoding='utf-8', newline='\n') as jf:
        jf.write('// 由 build_vector_l1.py 生成，勿手改\nwindow.VECTOR_L1 = ')
        json.dump(doc, jf, ensure_ascii=False, separators=(',', ':'))
        jf.write(';\n')
    pts = sum(len(r) for p in out_pol for r in p['rings'])
    print('已输出 vector_l1.json：%d 个政体、%d 个顶点、%.1f KB'
          % (len(out_pol), pts, os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
