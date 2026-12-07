# -*- coding: utf-8 -*-
"""一级地图（改进版）：真实历史边界 + 城邦紧凑近似。

数据：aourednik/historical-basemaps 的 world_1492（CC-BY-SA，见 source/historical/LICENSE）。
- 大国（法国、英格兰、卡斯蒂利亚、阿拉贡、教宗国、威尼斯、神罗、匈牙利、波兰-立陶宛、
  莫斯科、奥斯曼、马穆鲁克、哈夫斯、克里米亚、丹麦-挪威、条顿、塞浦路斯等）用真实多边形。
- 数据集里没有的小邦（佛罗伦萨、锡耶纳、米兰、热那亚、卢卡等）用「最近地点 + 半径上限」
  的紧凑区域，避免把法国那样的国家切成随机大块。

产出 docs/大地图/art/europe_1450_political.png
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
ART = os.path.join(ROOT, 'docs', '大地图', 'art')
HIST_DIR = os.path.join(ROOT, 'tools', 'map', 'source', 'historical')
LINDAT_PATH = os.path.join(HIST_DIR, 'lindat_political_1500.geojson')
LAND = os.path.join(ROOT, 'tools', 'map', 'source', 'ne_50m_land.geojson')

BOUNDS = dict(west=-12.0, east=48.0, south=24.0, north=72.0)
LCC = dict(lat1=35.0, lat2=65.0, lat0=50.0, lon0=15.0)
W, H = 3200, 2000
G = 460                      # 归属网格
MICRO_RADIUS_CELLS = 5.0     # 小邦半径上限（网格格数，约 50 km）

SEA = (24, 36, 50)
NONE_FILL = (86, 82, 72)
BORDER = (16, 16, 18)
INK = (240, 236, 224)

# LINDAT/CLARIAH-CZ《1450-1500 年欧洲政治边界》（CC BY 4.0）命名更细，
# 覆盖 historical-basemaps 缺失的意大利城邦、波希米亚、立陶宛等。优先用它。
LINDAT_MAP = {
    'pol_milan': ['Duchy of Milan'],
    'pol_florence': ['Republic of Florence'],
    'pol_siena': ['Republic of Siena'],
    'pol_lucca': ['Republic of Lucca'],
    'pol_genoa': ['Republic of Genoa'],
    'pol_savoy': ['Duchy of Savoy'],
    'pol_mantua': ['Marquisate of Mantua'],
    'pol_ferrara': ['Duchy of Ferrara'],
    'pol_urbino': ['Duchy of Urbino'],
    'pol_bohemia': ['Kingdom of Bohemia'],
    'pol_lithuania': ['Duchy of Lithuania'],
    'pol_burgundy': ['Duchy of Burgundy', 'County of Burgundy'],
    'pol_moldavia': ['Principality of Moldavia'],
    'pol_serbia': ['Serbia'],
    'pol_venice': ['Republic of Venice'],
    'pol_papal': ['Papal States'],
    'pol_naples': ['Kingdom of Naples', 'Kingdom of Sicily'],
}


def lindat_rings(geom):
    """LINDAT 的坐标是 Web 墨卡托（米），转成经纬度。"""
    def conv(c):
        if isinstance(c[0], (int, float)):
            x, y = c[0], c[1]
            lon = x / 111319.49079327358
            lat = math.degrees(2 * math.atan(math.exp(y / 6378137.0)) - math.pi / 2)
            return [lon, lat]
        return [conv(v) for v in c]
    return {'type': geom['type'], 'coordinates': conv(geom['coordinates'])}
# 优先用 1492（几何更细）；1492 里已经没有的（拜占庭、诺夫哥罗德等）退回 1400。
NAME_MAP = {
    'pol_france': [('France', 1492)],
    'pol_england': [('England', 1492)],
    'pol_scotland': [('Scotland', 1492)],
    'pol_castile': [('Castille', 1492), ('Castile', 1400)],
    'pol_aragon': [('Aragón', 1492), ('Aragon', 1492)],
    'pol_portugal': [('Portugal', 1492)],
    'pol_granada': [('Granada', 1400)],
    'pol_navarre': [('Navarre', 1492)],
    'pol_papal': [('Papal States', 1492)],
    'pol_venice': [('Venice', 1492)],
    'pol_hre': [('Holy Roman Empire', 1492)],
    'pol_hungary': [('Imperial Hungary', 1492), ('Kingdom of Hungary', 1400)],
    'pol_poland': [('Poland-Lithuania', 1492)],
    'pol_teutonic': [('Teutonic Knights', 1492)],
    'pol_kalmar': [('Denmark-Norway', 1492), ('Kalmar Union', 1400)],
    'pol_ottoman': [('Ottoman Empire', 1492)],
    'pol_mamluk': [('Mamluke Sultanate', 1492)],
    'pol_hafsid': [('Hafsid Caliphate', 1492)],
    'pol_muscovy': [('Grand Duchy of Moscow', 1492)],
    'pol_crimea': [('Crimean Khanate', 1492)],
    'pol_cyprus': [('Cyprus', 1492)],
    # 1492 已消失、1450 仍存在的：退回 1400 年的多边形
    'pol_byzantium': [('Byzantine Empire', 1400)],
    'pol_novgorod': [('Novgorod', 1400)],
    'pol_trebizond': [('Trebizond', 1400)],
    'pol_bosnia': [('Bosnia', 1400)],
    'pol_wallachia': [('Principality of Wallachia', 1400)],
    'pol_marinid': [('Morocco', 1400)],
    # 1400 年数据集把南意大利本土与西西里岛都叫 Sicily，用纬度过滤器只取本土
    'pol_naples': [('Sicily', 1400)],
    'pol_moldavia': [('Moldova', 1400)],
    'pol_tlemcen': [('Zayyanid Caliphate', 1492)],
}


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


def merc(deg):
    return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))


def unmerc(v):
    return math.degrees(2 * math.atan(math.exp(v)) - math.pi / 2)


def _font(size, bold=False):
    paths = (r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\msyhbd.ttf') if bold else ()
    for p in paths + (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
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
    out = []
    for lon, lat in ring:
        lon = lon + 360.0 * round((center - lon) / 360.0)
        out.append((lon, lat))
    return out


def bbox_max_lat(geom):
    best = -90.0
    for ring in rings(geom):
        for _, lat in ring:
            if lat > best:
                best = lat
    return best


# 同一名称下有多个面时，用过滤函数挑出正确的那块
NAME_FILTER = {
    # 南意大利本土那块到 42.6°N，西西里岛那块不超过 39°N
    'pol_naples': lambda g: bbox_max_lat(g) > 39.0,
}


def palette(polities):
    import colorsys
    out = {}
    n = len(polities)
    for i, p in enumerate(polities):
        h = (i * 0.618) % 1.0
        s = 0.55 + (i % 3) * 0.10
        v = 0.80 + (i % 4) * 0.05
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        out[p['id']] = (int(r * 255), int(g * 255), int(b * 255))
    return out


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        polities = json.load(f)
    with io.open(os.path.join(HIST_DIR, 'world_1492.geojson'), encoding='utf-8') as f:
        hist = {1492: json.load(f)}
    with io.open(os.path.join(HIST_DIR, 'world_1400.geojson'), encoding='utf-8') as f:
        hist[1400] = json.load(f)
    with io.open(LAND, encoding='utf-8') as f:
        land = json.load(f)

    pal = palette(polities)
    pids = [p['id'] for p in polities]
    pidx = {pid: i for i, pid in enumerate(pids)}
    matched = {k for k in set(NAME_MAP) | set(LINDAT_MAP) if k in pidx}

    # LINDAT 数据集：按 L3/L4 名称建索引，坐标转经纬度
    lindat_by_name = {}
    if os.path.exists(LINDAT_PATH):
        with io.open(LINDAT_PATH, encoding='utf-8') as f:
            ldoc = json.load(f)
        for feat in ldoc['features']:
            props = feat['properties']
            geom = lindat_rings(feat['geometry'])
            for key in ('L3', 'L4'):
                nm = str(props.get(key) or '').strip()
                if nm:
                    lindat_by_name.setdefault(nm, []).append(geom)

    # 数据集里按（年份, 名称）收集多边形
    by_name = {}
    for year, doc in hist.items():
        for feat in doc['features']:
            nm = str(feat['properties'].get('NAME') or '')
            by_name.setdefault((year, nm), []).append(feat['geometry'])

    # 低分辨率索引图
    gw, gh = G, int(G * H / W)
    idx_grid = np.full((gh, gw), -1, dtype=np.int16)
    base_img = Image.new('L', (gw, gh), 0)

    def geoms_for(pid):
        # 优先 LINDAT（1450-1500，命名更细）
        out = []
        for nm in LINDAT_MAP.get(pid, []):
            out.extend(lindat_by_name.get(nm, []))
        if out:
            return out
        for (nm, year) in NAME_MAP.get(pid, []):
            for geom in by_name.get((year, nm), []):
                flt = NAME_FILTER.get(pid)
                if flt and not flt(geom):
                    continue
                out.append(geom)
        return out

    def draw_polys(cands, value, pid=None):
        img = Image.new('L', (gw, gh), 0)
        dr = ImageDraw.Draw(img)
        any_hit = False
        if pid is not None:
            geoms = geoms_for(pid)
        else:
            geoms = []
            for (nm, year) in cands:
                geoms.extend(by_name.get((year, nm), []))
        for geom in geoms:
            for ring in rings(geom):
                ring = unwrap(ring)
                pts = []
                for lon, lat in ring:
                    x, y = px(lon, lat)
                    pts.append((x / W * gw, y / H * gh))
                if len(pts) > 2:
                    dr.polygon(pts, fill=255)
                    any_hit = True
        return img if any_hit else None

    # 先用「最近地点」铺满整张图，再用真实历史多边形覆盖。
    # 这样数据集里没有的政体（勃艮第、那不勒斯、米兰等）也有合理区域，不会留大片灰。
    pts = np.array([[px(l['lon'], l['lat'])[0] / W * gw, px(l['lon'], l['lat'])[1] / H * gh,
                     pidx.get(l['polity_id'], -1)] for l in locs], dtype=np.float64)
    valid = pts[:, 2] >= 0
    pts = pts[valid]
    # 这些政体在数据集里的归属是错的（例如 1492 的法国包括了 1450 的勃艮第），
    # 所以在真实多边形画完之后，用它们的最近地点区域盖回去。
    OVERRIDE = {
        'pol_burgundy', 'pol_savoy', 'pol_milan', 'pol_genoa', 'pol_naples',
        'pol_florence', 'pol_siena', 'pol_lucca', 'pol_mantua', 'pol_ferrara', 'pol_urbino',
    }
    OVERRIDE_RADIUS = 6.0

    X, Y = np.meshgrid(np.arange(gw) + 0.5, np.arange(gh) + 0.5)

    # 代价场：有托斯卡纳 DEM 的地方按坡度加价，让近似区域沿山脊分开
    cost = np.ones((gh, gw), dtype=np.float32)
    dem_path = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'heightmap.npy')
    meta_path = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'heightmap_meta.json')
    if os.path.exists(dem_path) and os.path.exists(meta_path):
        hm = np.load(dem_path).astype(np.float32)
        with io.open(meta_path, encoding='utf-8') as f:
            tb = json.load(f)['bounds']
        gy, gx = np.gradient(hm)
        slope = np.sqrt(gx * gx + gy * gy)
        slope = slope / (np.percentile(slope, 95) or 1.0)
        hh, hw = slope.shape
        mn, ms = merc(tb['north']), merc(tb['south'])
        mn_l1, ms_l1 = merc(BOUNDS['north']), merc(BOUNDS['south'])
        # 每个 L1 网格单元映射到 DEM 取坡度
        for j in range(gh):
            lat = unmerc(mn_l1 - (j + 0.5) / gh * (mn_l1 - ms_l1))
            if not (tb['south'] <= lat <= tb['north']):
                continue
            dj = int((mn - merc(lat)) / (mn - ms) * (hh - 1))
            dj = min(hh - 1, max(0, dj))
            for i in range(gw):
                lon = BOUNDS['west'] + (i + 0.5) / gw * (BOUNDS['east'] - BOUNDS['west'])
                if not (tb['west'] <= lon <= tb['east']):
                    continue
                di = int((lon - tb['west']) / (tb['east'] - tb['west']) * (hw - 1))
                di = min(hw - 1, max(0, di))
                cost[j, i] = 1.0 + 6.0 * min(1.5, float(slope[dj, di]))

    # 多源 Dijkstra：从每个地点出发，翻越高差代价更高
    import heapq
    labels = np.full((gh, gw), -1, dtype=np.int16)
    dist = np.full((gh, gw), np.inf, dtype=np.float32)
    heap = []
    for (cx, cy, pidv) in pts:
        j = min(gh - 1, max(0, int(cy - 0.5)))
        i = min(gw - 1, max(0, int(cx - 0.5)))
        if dist[j, i] > 0:
            dist[j, i] = 0.0
            labels[j, i] = int(pidv)
            heapq.heappush(heap, (0.0, j, i))
    nbrs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    while heap:
        d, j, i = heapq.heappop(heap)
        if d > dist[j, i]:
            continue
        lab = labels[j, i]
        for dj, di in nbrs:
            nj, ni = j + dj, i + di
            if nj < 0 or ni < 0 or nj >= gh or ni >= gw:
                continue
            step = cost[nj, ni] * (1.0 if dj == 0 or di == 0 else 1.414)
            nd = d + step
            if nd < dist[nj, ni] - 1e-6:
                dist[nj, ni] = nd
                labels[nj, ni] = lab
                heapq.heappush(heap, (nd, nj, ni))

    voro_grid = labels
    voro_d = dist
    # 离任何地点都太远的区域不再硬塞给某个政体，标为未建模（中性灰）
    voro_grid = np.where(voro_d > 45.0, np.int16(-1), voro_grid)

    idx_grid = voro_grid.copy()

    # 再用数据集里的真实边界覆盖大国
    for pid in sorted(matched):
        img = draw_polys(NAME_MAP.get(pid, []), pidx[pid], pid)
        if img is not None:
            idx_grid[np.array(img) > 0] = pidx[pid]

    # 最后把被真实多边形"吞掉"的小邦盖回来（只处理没有真实多边形的）
    for pid in sorted(OVERRIDE):
        if pid not in pidx or pid in matched:
            continue
        i = pidx[pid]
        idx_grid[(voro_grid == i) & (voro_d <= OVERRIDE_RADIUS)] = i

    # 陆地遮罩（全分辨率）
    mask = Image.new('L', (W, H), 0)
    mdr = ImageDraw.Draw(mask)
    for feat in land['features']:
        for ring in rings(feat['geometry']):
            ring = unwrap(ring)
            pts2 = [px(p[0], p[1]) for p in ring]
            if len(pts2) > 2:
                mdr.polygon(pts2, fill=255)

    colors = np.zeros((len(pids), 3), dtype=np.uint8)
    for pid, i in pidx.items():
        colors[i] = pal[pid]
    colors_none = np.array(NONE_FILL, dtype=np.uint8)

    rgb = np.where(idx_grid[..., None] >= 0,
                   colors[np.clip(idx_grid, 0, len(pids) - 1)],
                   colors_none)
    fill = Image.fromarray(rgb.astype(np.uint8), 'RGB').resize((W, H), Image.NEAREST)
    base = Image.new('RGB', (W, H), SEA)
    base.paste(fill, (0, 0), mask)
    base = Image.blend(base, Image.new('RGB', (W, H), (20, 22, 26)), 0.10)

    # 边界：网格差分
    b = np.zeros_like(idx_grid, dtype=bool)
    b[:-1, :] |= idx_grid[:-1, :] != idx_grid[1:, :]
    b[:, :-1] |= idx_grid[:, :-1] != idx_grid[:, 1:]
    border = Image.fromarray((b * 255).astype(np.uint8), 'L').resize((W, H), Image.NEAREST)
    border = border.filter(ImageFilter.MaxFilter(3))
    border = Image.composite(border, Image.new('L', (W, H), 0), mask)
    base = Image.composite(Image.new('RGB', (W, H), BORDER), base, border)

    # 近似区域：斜纹标记，与真实历史边界区分开
    approx_ids = sorted({pidx[p] for p in OVERRIDE if p in pidx})
    approx_grid = np.isin(idx_grid, approx_ids)
    approx_mask = Image.fromarray((approx_grid * 255).astype(np.uint8), 'L').resize(
        (W, H), Image.NEAREST)
    approx_mask = Image.composite(approx_mask, Image.new('L', (W, H), 0), mask)

    yy, xx = np.mgrid[0:H, 0:W]
    hatch = (((xx + yy) % 16) < 3).astype(np.uint8) * 255
    hatch_mask = Image.composite(Image.fromarray(hatch, 'L'),
                                 Image.new('L', (W, H), 0), approx_mask)
    base = Image.composite(Image.new('RGB', (W, H), (246, 242, 232)), base,
                           hatch_mask.point(lambda v: 100 if v else 0))

    # 真实大国的多边形轮廓：先画浅色外描边，再画深色内描边（CK3 式双层边）
    dr = ImageDraw.Draw(base)
    for pid in sorted(matched):
        for geom in geoms_for(pid):
            for ring in rings(geom):
                ring = unwrap(ring)
                pts2 = [px(p[0], p[1]) for p in ring]
                if len(pts2) > 2:
                    dr.line(pts2 + [pts2[0]], fill=(246, 242, 230), width=6)
    for pid in sorted(matched):
        for geom in geoms_for(pid):
            for ring in rings(geom):
                ring = unwrap(ring)
                pts2 = [px(p[0], p[1]) for p in ring]
                if len(pts2) > 2:
                    dr.line(pts2 + [pts2[0]], fill=BORDER, width=3)

    # 海岸线：外深内浅的双层描边，让陆地从海里读出来
    for feat in land['features']:
        for ring in rings(feat['geometry']):
            ring = unwrap(ring)
            pts2 = [px(p[0], p[1]) for p in ring]
            if len(pts2) > 2:
                dr.line(pts2 + [pts2[0]], fill=(120, 116, 100), width=4)
    for feat in land['features']:
        for ring in rings(feat['geometry']):
            ring = unwrap(ring)
            pts2 = [px(p[0], p[1]) for p in ring]
            if len(pts2) > 2:
                dr.line(pts2 + [pts2[0]], fill=(14, 18, 24), width=2)

    # 羊皮纸质感：细噪声 + 轻微暖色 + 暗角，压在文字与 UI 之下
    rng = np.random.default_rng(7)
    arr = np.array(base, dtype=np.float32)
    arr += rng.normal(0.0, 4.5, (H, W, 1)).astype(np.float32)
    arr[..., 0] *= 1.012
    arr[..., 2] *= 0.988
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vig = np.clip(1.0 - 0.20 * np.clip(dist - 0.55, 0.0, 1.0), 0.0, 1.0)[..., None]
    arr = np.clip(arr * vig, 0, 255)
    base = Image.fromarray(arr.astype(np.uint8), 'RGB')
    dr = ImageDraw.Draw(base)

    # 首府标记：实心圆 + 深色环 + 中心高光，比纯文字更易读
    for p in polities:
        cap = p.get('capital_id')
        if not cap:
            continue
        loc = next((l for l in locs if l['id'] == cap), None)
        if not loc:
            continue
        cx, cy = px(loc['lon'], loc['lat'])
        r = 7
        dr.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(24, 22, 20))
        dr.ellipse([cx - r, cy - r, cx + r, cy + r],
                   fill=pal.get(p['id'], (200, 198, 190)))
        dr.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(250, 248, 240))

    # 标签：按地点数从多到少排，逐个找不重叠的位置；放不下就跳过
    placed = []

    PAD = 8  # 标签之间留出间距，单纯不重叠仍然读不清

    def overlaps(box):
        for b in placed:
            if not (box[2] + PAD < b[0] or box[0] > b[2] + PAD or
                    box[3] + PAD < b[1] or box[1] > b[3] + PAD):
                return True
        return False

    order = sorted(polities, key=lambda p: -sum(1 for l in locs if l['polity_id'] == p['id']))
    for p in order:
        own = [l for l in locs if l['polity_id'] == p['id']]
        if len(own) < 2:
            continue
        cx = sum(px(l['lon'], l['lat'])[0] for l in own) / len(own)
        cy = sum(px(l['lon'], l['lat'])[1] for l in own) / len(own)
        # 小邦用更小的字号，避免意大利一带挤成一团
        base_fs = 11 + 6 * math.log(len(own) + 1)
        fs = int(max(13 if len(own) < 3 else 15, min(30, base_fs)))
        txt = p['name_zh']
        w = len(txt) * fs
        h = fs + 6
        tried = None
        # 先试重心，再按环形偏移尝试
        for (dx, dy) in [(0, 0)] + [(dx, dy) for r in (0.7, 1.5, 2.6)
                                    for dx, dy in ((0, -r), (0, r), (-r, 0), (r, 0),
                                                   (-r, -r), (r, -r), (-r, r), (r, r))]:
            bx = cx - w / 2 + dx * fs
            by = cy - h / 2 + dy * fs
            box = (bx, by, bx + w, by + h)
            if box[0] < 8 or box[1] < 70 or box[2] > W - 8 or box[3] > H - 40:
                continue
            if not overlaps(box):
                tried = (bx, by, box)
                break
        if tried is None:
            continue
        bx, by, box = tried
        placed.append(box)
        # 标签被推得较远时画一条引线，避免看起来落在邻国境内
        lcx, lcy = bx + w / 2, by + h / 2
        if math.hypot(lcx - cx, lcy - cy) > fs * 0.8:
            dr.line([(cx, cy), (lcx, lcy)], fill=(210, 206, 194), width=1)
        # 大国用粗体，小邦用常规，形成标签层级
        dr.text((bx, by), txt, fill=INK, font=_font(fs, bold=len(own) >= 8))

    # 经纬网（每 5°），淡到不抢边界
    grid_col = (78, 84, 92)
    for lon in range(-10, 50, 5):
        pts3 = [px(lon, lat) for lat in [BOUNDS['south'] + i for i in range(0, 49, 2)]]
        dr.line(pts3, fill=grid_col, width=1)
    for lat in range(25, 75, 5):
        pts3 = [px(lon, lat) for lon in [BOUNDS['west'] + i for i in range(0, 61, 2)]]
        dr.line(pts3, fill=grid_col, width=1)

    # 比例尺：取 45°N 上 1° 经度的地面距离做基准
    lat_bar = 45.0
    d_deg = 1.0
    ground_km = 111.32 * math.cos(math.radians(lat_bar)) * d_deg
    x_a, y_a = px(10.0, lat_bar)
    x_b, y_b = px(10.0 + d_deg, lat_bar)
    px_per_km = abs(x_b - x_a) / ground_km
    bar_km = 500
    bar_px = bar_km * px_per_km
    bx0, by0 = 70, H - 110
    dr.rectangle([bx0 - 10, by0 - 30, bx0 + bar_px + 30, by0 + 34], fill=(10, 12, 16))
    dr.line([(bx0, by0), (bx0 + bar_px, by0)], fill=INK, width=4)
    for k in range(0, bar_km + 1, 100):
        xx = bx0 + k * px_per_km
        dr.line([(xx, by0 - 8), (xx, by0 + 8)], fill=INK, width=2)
    dr.text((bx0, by0 + 10), '0', fill=INK, font=_font(14))
    dr.text((bx0 + bar_px - 20, by0 + 10), '%d km' % bar_km, fill=INK, font=_font(14))

    # 图例：真实边界 / 近似区域 / 未建模
    ly = 92
    dr.rectangle([22, ly, 540, ly + 118], fill=(10, 12, 16))
    dr.text((38, ly + 8), '实线 = 历史边界；1450 年存在而 1500 已亡的政体取自 1400 年数据', fill=INK, font=_font(16))
    for k in range(0, 3):
        dr.line([(38, ly + 44 + k * 8), (38 + 14, ly + 38 + k * 8)], fill=INK, width=2)
    dr.text((60, ly + 38), '斜纹区域 = 近似（数据集无此政体）', fill=INK, font=_font(16))
    dr.rectangle([38, ly + 74, 52, ly + 86], fill=NONE_FILL)
    dr.text((60, ly + 72), '灰色 = 未建模（距已知地点过远）', fill=INK, font=_font(16))

    # 经纬度标注
    for lon in range(-10, 50, 10):
        x, _ = px(lon, BOUNDS['south'] + 0.6)
        dr.text((x + 3, H - 40), '%d°E' % lon if lon >= 0 else '%d°W' % -lon,
                fill=(150, 150, 140), font=_font(14))
    for lat in range(30, 75, 10):
        _, y = px(BOUNDS['west'] + 0.6, lat)
        dr.text((26, y - 8), '%d°N' % lat, fill=(150, 150, 140), font=_font(14))

    dr.rectangle([0, 0, W, 62], fill=(10, 12, 16))
    dr.text((22, 12), '一级地图 · 欧洲政治版图 1450', fill=INK, font=_font(28))
    dr.text((W - 520, 20), 'LINDAT 1450–1500（CC BY 4.0） + historical-basemaps', fill=(160, 160, 150), font=_font(16))

    # 图例：真实边界 vs 近似区域
    ly = 96
    dr.rectangle([22, ly, 470, ly + 78], fill=(10, 12, 16))
    dr.rectangle([36, ly + 16, 36, ly + 16], fill=INK)
    dr.text((52, ly + 6), '实线 = 历史边界；1450 年存在而 1500 已亡的政体取自 1400 年数据', fill=INK, font=_font(18))
    for k in range(0, 180, 16):
        dr.line([(38, ly + 44 + k * 0), (38 + 12, ly + 38)], fill=INK, width=2)
    dr.text((52, ly + 40), '斜纹区域 = 近似（数据集无此政体）', fill=INK, font=_font(18))

    out = os.path.join(ART, 'europe_1450_political.png')
    base.save(out)
    print('已输出', out)
    print('匹配到真实边界的政体 %d / %d' % (len(matched), len(pids)))

    # 边界来源清单：哪些是史料边界、哪些是近似
    sources = {}
    for pid in pids:
        found = next((n for n in LINDAT_MAP.get(pid, []) if n in lindat_by_name), None)
        if found:
            sources[pid] = dict(boundary='historical', dataset='lindat-1450-1500',
                                year=1500, feature=found,
                                license='CC BY 4.0', confidence='史料')
        elif pid in NAME_MAP:
            (nm, yr) = NAME_MAP[pid][0]
            sources[pid] = dict(boundary='historical', dataset='historical-basemaps',
                                year=yr, feature=nm, confidence='史料')
        elif pid in OVERRIDE:
            sources[pid] = dict(boundary='approximate', method='nearest-node-radius',
                                radius_km=60, confidence='推测')
        else:
            sources[pid] = dict(boundary='approximate', method='nearest-node',
                                confidence='推测')
    with io.open(os.path.join(DATA, 'polity_sources.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        json.dump(dict(
            note='边界来源与可信度。historical=来自历史数据集；approximate=按最近地点近似，不是史料。',
            polities=sources), f, ensure_ascii=False, indent=1)
    print('已输出 polity_sources.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
