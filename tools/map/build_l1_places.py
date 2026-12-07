# -*- coding: utf-8 -*-
"""从 Natural Earth 10m 人口点导出全欧"有名聚落"，补二级的聚落层。

来源：https://naciscdn.org/naturalearth/10m/cultural/ne_10m_populated_places.zip
（Natural Earth，公有领域）

注意：这些是**现代**地名与人口，不是 1450 年实况；只用作地图密度与名称层，
图例里要注明。1450 年已消失或改名的城镇不会自动纠正。

产出 docs/大地图/审查器/l1_places.js
"""
import io
import json
import os
import sys
import zipfile

import shapefile  # pyshp

ROOT = r'F:\文艺复兴游戏开发'
ZIP = os.path.join(ROOT, 'tools', 'map', 'source', 'ne', 'ne_10m_populated_places.zip')
META = os.path.join(ROOT, 'docs', '大地图', 'data', 'map_meta.json')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'l1_places.js')


def main():
    with io.open(META, encoding='utf-8') as f:
        b = json.load(f)['bounds']

    with zipfile.ZipFile(ZIP) as z:
        base = None
        for n in z.namelist():
            if n.endswith('.shp'):
                base = n[:-4]
                break
        z.extract(base + '.shp', os.path.join(ROOT, 'tools', 'map', 'source', 'ne'))
        z.extract(base + '.dbf', os.path.join(ROOT, 'tools', 'map', 'source', 'ne'))

    shp = os.path.join(ROOT, 'tools', 'map', 'source', 'ne', os.path.basename(base) + '.shp')
    r = shapefile.Reader(shp, encoding='utf-8')
    fields = [f[0] for f in r.fields[1:]]
    out = []
    for sr in r.iterShapeRecords():
        rec = sr.record.as_dict()
        lon, lat = sr.shape.points[0]
        if not (b['west'] <= lon <= b['east'] and b['south'] <= lat <= b['north']):
            continue
        name = rec.get('NAME_ZH') or rec.get('NAME')
        if not name:
            continue
        pop = rec.get('POP_MAX') or 0
        out.append(dict(
            n=name,
            en=rec.get('NAME') or '',
            lon=round(lon, 4),
            lat=round(lat, 4),
            pop=int(pop),
            sr=int(rec.get('SCALERANK') or 10),
            adm=rec.get('ADM0NAME') or '',
        ))

    # 大城在前，便于按人口限量显示
    out.sort(key=lambda x: (-x['pop'], x['n']))
    doc = dict(
        note='Natural Earth 10m 人口点（现代地名与人口，非 1450 实况），仅作聚落密度与名称层',
        places=out,
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_l1_places.py 生成，勿手改\nwindow.L1_PLACES = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('聚落 %d 个（有名），%.0f KB' % (len(out), os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
