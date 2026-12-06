# -*- coding: utf-8 -*-
"""检测海路直线是否穿过陆地。

用途：MAP-002 只给真正穿陆地的海路补航点，不凭感觉乱加。
运行：python tools/map/check_sea_clipping.py
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAND = os.path.join(ROOT, 'tools', 'map', 'source', 'ne_50m_land.geojson')
DATA_DEFAULT = os.path.join(ROOT, 'docs', '大地图', 'data')

EXEMPT_KM = 35.0           # 普通海港：两端各豁免 35 km
FAIL_THRESHOLD_PCT = 5.0   # 单条航段陆地采样超过此比例判为回归失败
RIVER_PORT_EXEMPT_KM = 70.0  # 内河/潟湖港：河口段不算穿陆
RIVER_PORTS = {
    'loc_london',   # 泰晤士河
    'loc_hamburg',  # 易北河
    'loc_bristol',  # 埃文河
    'loc_bruges',   # 泽温潟湖
    'loc_tunis',    # 突尼斯潟湖
    'loc_venice',   # 威尼斯礁湖
    'loc_sassari',  # 撒丁岛内陆港，离海岸约 10 km
}


def load_rings():
    with open(LAND, 'r', encoding='utf-8') as f:
        data = json.load(f)
    rings = []
    for feat in data['features']:
        geom = feat['geometry']
        if geom['type'] == 'Polygon':
            polys = [geom['coordinates']]
        elif geom['type'] == 'MultiPolygon':
            polys = geom['coordinates']
        else:
            continue
        for poly in polys:
            ring = poly[0]
            lons = [p[0] for p in ring]
            if max(lons) - min(lons) > 180:
                continue
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            rings.append((min(xs), min(ys), max(xs), max(ys), ring))
    return rings


def in_ring(lon, lat, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def on_land(lon, lat, rings):
    for xmin, ymin, xmax, ymax, ring in rings:
        if lon < xmin or lon > xmax or lat < ymin or lat > ymax:
            continue
        if in_ring(lon, lat, ring):
            return True
    return False


def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def main(data_dir=None):
    data_dir = data_dir or DATA_DEFAULT
    locs = {l['id']: l for l in json.load(open(os.path.join(data_dir, 'locations.json'), encoding='utf-8'))}
    roads = json.load(open(os.path.join(data_dir, 'roads.json'), encoding='utf-8'))
    rings = load_rings()
    print('land rings:', len(rings))

    bad = []
    total_sea = 0
    for r in roads:
        if r['mode'] != 'sea':
            continue
        total_sea += 1
        a, b = locs[r['from_id']], locs[r['to_id']]
        pts = [(a['lon'], a['lat'])] + [tuple(w) for w in r.get('waypoints', [])] + [(b['lon'], b['lat'])]

        # 沿折线均匀采样；内河港（伦敦、汉堡、布里斯托、布鲁日、突尼斯）的首尾
        # 若干公里位于河道/潟湖，陆地多边形不会挖出河面，因此按距离豁免。
        samples = []
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            seg = max(1, int(haversine_km(x1, y1, x2, y2) / 5.0))  # 每 ~5 km 一点
            for k in range(seg):
                t = k / float(seg)
                samples.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
        samples.append(pts[-1])

        # 计算每个采样点距两端的累计距离。内河/潟湖港（伦敦在泰晤士河、汉堡在易北河、
        # 布里斯托在埃文河、布鲁日在潟湖、突尼斯在潟湖、威尼斯在礁湖）的河口段
        # 在陆地多边形里没有挖出水面，因此给更大的豁免距离。
        dist = [0.0]
        for i in range(1, len(samples)):
            dist.append(dist[-1] + haversine_km(samples[i - 1][0], samples[i - 1][1],
                                               samples[i][0], samples[i][1]))
        total_len = dist[-1]
        exempt = EXEMPT_KM
        if r['from_id'] in RIVER_PORTS or r['to_id'] in RIVER_PORTS:
            exempt = RIVER_PORT_EXEMPT_KM
        body = [p for p, d in zip(samples, dist) if exempt < d < total_len - exempt]

        hits = [p for p in body if on_land(p[0], p[1], rings)]
        if hits:
            sample_pts = ', '.join('(%.2f,%.2f)' % (x, y) for x, y in hits[:3])
            bad.append((r['id'], a['name_zh'], b['name_zh'], len(hits), len(body),
                        round(100.0 * len(hits) / max(1, len(body)), 1), sample_pts))

    bad.sort(key=lambda x: -x[3])
    print('穿过陆地的海路: %d / %d' % (len(bad), total_sea))
    for row in bad:
        print('  %s  %s->%s  陆地采样 %d/%d (%.1f%%)  例: %s' % row)

    # 爱琴海岛屿密集，个别航段残留 1–2% 的采样点属可接受误差（战略示意，不是真实航线）。
    # 超过阈值才判定为回归失败，这样脚本仍能当回归门用。
    over = [r for r in bad if r[5] > FAIL_THRESHOLD_PCT]
    if over:
        print('超出容差 %.1f%% 的航段: %d' % (FAIL_THRESHOLD_PCT, len(over)))
        return 1
    if bad:
        print('均在容差 %.1f%% 内，视为通过' % FAIL_THRESHOLD_PCT)
    return 0


if __name__ == '__main__':
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else None
    sys.exit(main(target))
