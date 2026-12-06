# -*- coding: utf-8 -*-
"""校验欧洲图与托斯卡纳图之间的衔接表。

用法：python tools/map/check_links.py
只读，不改数据。
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EUROPE = os.path.join(ROOT, 'docs', '大地图', 'data')
TOSCANA = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data')

errors = []


def load(base, name):
    with io.open(os.path.join(base, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def main():
    eu_locs = {l['id']: l for l in load(EUROPE, 'locations')}
    to_locs = {l['id']: l for l in load(TOSCANA, 'locations')}
    link = load(TOSCANA, 'link')

    entries = link.get('entries', [])
    if not entries:
        errors.append('link.entries 为空')

    seen_eu, seen_to = set(), set()
    for e in entries:
        eu = e.get('europe_location_id')
        to = e.get('toscana_location_id')
        if eu not in eu_locs:
            errors.append('欧洲图没有地点 %s' % eu)
        if to not in to_locs:
            errors.append('托斯卡纳图没有地点 %s' % to)
        if eu in seen_eu:
            errors.append('欧洲地点重复映射：%s' % eu)
        if to in seen_to:
            errors.append('托斯卡纳地点重复映射：%s' % to)
        seen_eu.add(eu)
        seen_to.add(to)
        # 欧洲侧地点应属于 reg_tuscany
        if eu in eu_locs and eu_locs[eu].get('region_id') != 'reg_tuscany':
            errors.append('欧洲地点 %s 的 region_id 是 %s，不是 reg_tuscany'
                          % (eu, eu_locs[eu].get('region_id')))
        # 本图侧地点的 region_id 固定
        if to in to_locs and to_locs[to].get('region_id') != 'reg_tuscany':
            errors.append('托斯卡纳地点 %s 的 region_id 不是 reg_tuscany' % to)

    # 默认出入口必须在表里，或至少存在
    de, dx = link.get('default_entry'), link.get('default_exit')
    if de and de not in to_locs:
        errors.append('default_entry %s 不在托斯卡纳图' % de)
    if dx and dx not in eu_locs:
        errors.append('default_exit %s 不在欧洲图' % dx)
    if de and de not in seen_to:
        errors.append('default_entry %s 不在 entries 的托斯卡纳侧' % de)
    if dx and dx not in seen_eu:
        errors.append('default_exit %s 不在 entries 的欧洲侧' % dx)

    # 覆盖度：欧洲图 reg_tuscany 的地点是否都映射了
    eu_tuscany = {i for i, l in eu_locs.items() if l.get('region_id') == 'reg_tuscany'}
    missing = sorted(eu_tuscany - seen_eu)
    if missing:
        errors.append('欧洲图 reg_tuscany 有未映射的地点：%s' % ', '.join(missing))

    print('衔接 %d 条；欧洲图 reg_tuscany 地点 %d 个，已映射 %d 个'
          % (len(entries), len(eu_tuscany), len(eu_tuscany & seen_eu)))
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
