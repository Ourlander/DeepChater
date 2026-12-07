# -*- coding: utf-8 -*-
"""给 3D 地图补"城市资料"：把 172 个历史参考城市按重要度分级，
再附上一份可选的现代聚落表（Natural Earth），供 Codex 的 3D 原型做标签分级。

产出目录 docs/大地图/数据/3D地图资料/
  cities_ranked.json   历史参考城市 + tier（0 首都 / 1 重要 / 2 一般 / 3 小城）
  cities_modern.json   现代聚落（可选图层，明确标注"现代"）
  README.md            字段说明与使用建议
"""
import io
import json
import os
import sys

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')
OUT = os.path.join(ROOT, 'docs', '大地图', '数据', '3D地图资料')


def load(name):
    with io.open(os.path.join(V, name), encoding='utf-8') as f:
        t = f.read()
    return json.loads(t[t.index('{'):].rstrip().rstrip(';'))


def main():
    os.makedirs(OUT, exist_ok=True)
    cities = load('l1_cities.js')['cities']

    # tier：首都 0；其余按所属政体规模 pn 降序排序
    others = [c for c in cities if c.get('t') != 'capital']
    others.sort(key=lambda c: -(c.get('pn') or 0))
    tier = {}
    for c in cities:
        if c.get('t') == 'capital':
            tier[c['id']] = 0
    for i, c in enumerate(others):
        tier[c['id']] = 1 if i < 16 else (2 if i < 48 else 3)

    out = []
    for c in cities:
        out.append(dict(
            id=c['id'], name=c['n'], lon=c['lon'], lat=c['lat'],
            type=c.get('t'), polity_size=c.get('pn'), tier=tier[c['id']],
            source='L1_CITIES（1450 历史参考，DSH 维护）',
        ))
    out.sort(key=lambda c: (c['tier'], -(c['polity_size'] or 0)))

    with io.open(os.path.join(OUT, 'cities_ranked.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(
            note='1450 历史参考城市；tier 0 首都 / 1 重要 / 2 一般 / 3 小城。'
                 'tier 用于按视距分级显示，不是人口统计。',
            cities=out), f, ensure_ascii=False, indent=1)

    # 现代聚落（可选）
    places = load('l1_places.js')['places']
    with io.open(os.path.join(OUT, 'cities_modern.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(
            note='Natural Earth 现代地名与人口，仅作密度参考；**不是 1450 实况**，默认不显示。',
            places=[dict(name=p['n'], en=p.get('en'), lon=p['lon'], lat=p['lat'],
                         pop=p.get('pop'), country=p.get('adm')) for p in places]),
            f, ensure_ascii=False)

    counts = {t: sum(1 for c in out if c['tier'] == t) for t in (0, 1, 2, 3)}
    print('历史城市 %d 个，tier 分布 %s' % (len(out), counts))
    print('现代聚落 %d 个（可选）' % len(places))
    return 0


if __name__ == '__main__':
    sys.exit(main())
