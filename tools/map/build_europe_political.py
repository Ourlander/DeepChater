# -*- coding: utf-8 -*-
"""一级地图：欧洲政治版图（平面，政体填色 + 国界）。

对标《钢铁雄心4》《十字军之王》的政区模式：整块领土按政体上色，
边界线只在政体之间出现，其余地形细节压暗作为底图。

产出 docs/大地图/art/europe_1450_political.png
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
ART = os.path.join(ROOT, 'docs', '大地图', 'art')
LAND = os.path.join(ROOT, 'tools', 'map', 'source', 'ne_50m_land.geojson')

BOUNDS = dict(west=-12.0, east=48.0, south=24.0, north=72.0)
LCC = dict(lat1=35.0, lat2=65.0, lat0=50.0, lon0=15.0)
W, H = 3200, 2000
GRID = 460

SEA = (26, 38, 52)
LAND_BASE = (78, 74, 64)
BORDER = (18, 18, 20)
INK = (240, 236, 224)


def _lcc():
    a = 6378137.0
    e = math.sqrt(1 - (6356752.314245 / a) ** 2)
    lat1, lat2, lat0, lon0 = (math.radians(LCC[k]) for k in ('lat1', 'lat2', 'lat0', 'lon0'))

    def m(p):
        return math.cos(p) / math.sqrt(1 - e * e * math.sin(p) ** 2)

    def t(p):
        return math.tan(math.pi / 4 - p / 2) / ((1 - e * math.sin(p)) / (1 + e * math.sin(p))) ** (e / 2)

    n = (math.log(m(lat1)) - math.log(m(lat2))) / (math.log(t(lat1)) - math.log(t(lat2)))
    F = m(lat1) / (n * t(lat1) ** n)
    return dict(a=a, e=e, n=n, F=F, rho0=a * F * t(lat0) ** n, lon0=lon0)


C = _lcc()


def proj(lon, lat):
    phi, lam = math.radians(lat), math.radians(lon)
    t = math.tan(math.pi / 4 - phi / 2) / ((1 - C['e'] * math.sin(phi)) / (1 + C['e'] * math.sin(phi))) ** (C['e'] / 2)
    rho = C['a'] * C['F'] * t ** C['n']
    th = C['n'] * (lam - C['lon0'])
    return rho * math.sin(th), C['rho0'] - rho * math.cos(th)


_c = [proj(BOUNDS['west'], BOUNDS['south']), proj(BOUNDS['east'], BOUNDS['north']),
      proj(BOUNDS['west'], BOUNDS['north']), proj(BOUNDS['east'], BOUNDS['south'])]
X0, Y0 = min(p[0] for p in _c), min(p[1] for p in _c)
X1, Y1 = max(p[0] for p in _c), max(p[1] for p in _c)
S = min(W / (X1 - X0), H / (Y1 - Y0))
OX, OY = (W - (X1 - X0) * S) / 2, (H - (Y1 - Y0) * S) / 2


def px(lon, lat):
    x, y = proj(lon, lat)
    return ((x - X0) * S + OX, H - ((y - Y0) * S + OY))


def _font(size):
    for p in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def rings(geom):
    if geom['type'] == 'Polygon':
        for r in geom['coordinates']:
            yield r
    elif geom['type'] == 'MultiPolygon':
        for poly in geom['coordinates']:
            for r in poly:
                yield r


def unwrap(ring, center=15.0):
    """把经度展开到 center 附近，避免欧亚大陆这种跨 180° 的环被整块跳过。"""
    out = []
    for lon, lat in ring:
        lon = lon + 360.0 * round((center - lon) / 360.0)
        out.append((lon, lat))
    return out


def polity_palette(polities):
    """给 45 个政体分配彼此可分的颜色：按色相环均匀取样。"""
    import colorsys
    out = {}
    n = len(polities)
    for i, p in enumerate(polities):
        h = (i / max(1, n)) * 0.85 + 0.02
        s = 0.52 + (i % 3) * 0.12
        v = 0.78 + (i % 4) * 0.06
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        out[p['id']] = (int(r * 255), int(g * 255), int(b * 255))
    return out


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        polities = json.load(f)
    with io.open(os.path.join(DATA, 'regions.json'), encoding='utf-8') as f:
        regions = json.load(f)
    with io.open(LAND, encoding='utf-8') as f:
        land = json.load(f)

    pal = polity_palette(polities)
    pol_ids = [p['id'] for p in polities]
    idx = {pid: i for i, pid in enumerate(pol_ids)}

    # 中间层：政体 × 区域 = 行政区（类似维多利亚3的州）
    units = sorted({(l['polity_id'], l['region_id']) for l in locs
                    if l.get('polity_id') and l.get('region_id')})
    unit_index = {u: i for i, u in enumerate(units)}

    def unit_color(u):
        pid, rid = u
        r, g, b = pal.get(pid, (150, 150, 150))
        # 同一政体内按区域调明度，形成色系
        k = sum(ord(c) for c in rid) % 5
        f = 0.82 + k * 0.09
        return (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))

    # 陆地遮罩
    mask = Image.new('L', (W, H), 0)
    mdr = ImageDraw.Draw(mask)
    for feat in land['features']:
        for ring in rings(feat['geometry']):
            ring = unwrap(ring)
            pts = [px(p[0], p[1]) for p in ring]
            if len(pts) > 2:
                mdr.polygon(pts, fill=255)

    # 归属网格：每格取最近地点，记录其行政区与政体
    pts = np.array([[px(l['lon'], l['lat'])[0], px(l['lon'], l['lat'])[1],
                     unit_index.get((l.get('polity_id'), l.get('region_id')), -1)]
                    for l in locs], dtype=np.float64)
    valid = pts[:, 2] >= 0
    pts = pts[valid]

    gw, gh = GRID, int(GRID * H / W)
    X, Y = np.meshgrid((np.arange(gw) + 0.5) / gw * W, (np.arange(gh) + 0.5) / gh * H)
    d = (X[..., None] - pts[:, 0]) ** 2 + (Y[..., None] - pts[:, 1]) ** 2
    grid = pts[np.argmin(d, axis=2), 2].astype(np.int16)
    del d

    unit_rgb = np.zeros((len(units), 3), dtype=np.uint8)
    unit_pol = np.zeros(len(units), dtype=np.int16)
    for i, u in enumerate(units):
        unit_rgb[i] = unit_color(u)
        unit_pol[i] = idx.get(u[0], -1)
    pol_grid = unit_pol[grid]

    fill_small = Image.fromarray(unit_rgb[grid], 'RGB').resize((W, H), Image.BILINEAR)
    base = Image.new('RGB', (W, H), SEA)
    base.paste(fill_small, (0, 0), mask)

    # 暗化底图，让边界和标签突出
    base = Image.blend(base, Image.new('RGB', (W, H), (26, 28, 32)), 0.14)

    from PIL import ImageFilter

    def border_mask(arr):
        b = np.zeros_like(arr, dtype=bool)
        b[:-1, :] |= arr[:-1, :] != arr[1:, :]
        b[:, :-1] |= arr[:, :-1] != arr[:, 1:]
        img = Image.fromarray((b * 255).astype(np.uint8), 'L').resize((W, H), Image.BILINEAR)
        img = img.point(lambda v: 255 if v > 120 else 0)
        return Image.composite(img, Image.new('L', (W, H), 0), mask)

    # 行省界（同政体内部）：细、浅
    province_border = border_mask(grid).filter(ImageFilter.MaxFilter(3))
    base = Image.composite(Image.new('RGB', (W, H), (44, 40, 36)), base, province_border)

    # 国界：粗、黑
    polity_border = border_mask(pol_grid).filter(ImageFilter.MaxFilter(5))
    base = Image.composite(Image.new('RGB', (W, H), BORDER), base, polity_border)

    # 海岸线
    dr = ImageDraw.Draw(base)
    for feat in land['features']:
        for ring in rings(feat['geometry']):
            ring = unwrap(ring)
            pts2 = [px(p[0], p[1]) for p in ring]
            if len(pts2) > 2:
                dr.line(pts2 + [pts2[0]], fill=(12, 16, 22), width=2)

    # 政体名：取其领土重心；只有一两个地点的政体不再标注，避免糊成一团
    for p in polities:
        own = [l for l in locs if l['polity_id'] == p['id']]
        if len(own) < 3:
            continue
        cx = sum(px(l['lon'], l['lat'])[0] for l in own) / len(own)
        cy = sum(px(l['lon'], l['lat'])[1] for l in own) / len(own)
        fs = max(15, min(32, 11 + 6 * math.log(len(own) + 1)))
        txt = p['name_zh']
        font = _font(int(fs))
        w = len(txt) * fs
        dr.text((cx - w / 2, cy), txt, fill=INK, font=font)

    dr.rectangle([0, 0, W, 64], fill=(12, 14, 18))
    dr.text((24, 14), '一级地图 · 欧洲政治版图 1450', fill=INK, font=_font(30))
    dr.text((W - 460, 20), '政体填色 · 国界 · 平面模式', fill=(170, 170, 160), font=_font(18))

    out = os.path.join(ART, 'europe_1450_political.png')
    base.save(out)
    print('已输出', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
