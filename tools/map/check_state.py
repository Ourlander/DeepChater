# -*- coding: utf-8 -*-
"""校验地图状态层（地块与事件表）是否自洽。

检查：地块数与地点数一致、地块引用的地点/政体存在、事件按日期有序、事件里的地点与政体存在、
每个政体至少有一个地块。用法：python tools/map/check_state.py
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
STATE = os.path.join(ROOT, 'docs', '大地图', 'state')
if len(sys.argv) > 1:
    STATE = sys.argv[1] if os.path.isabs(sys.argv[1]) else os.path.join(ROOT, sys.argv[1])
if len(sys.argv) > 2:
    DATA = sys.argv[2] if os.path.isabs(sys.argv[2]) else os.path.join(ROOT, sys.argv[2])


def main():
    errors = []
    with io.open(os.path.join(STATE, 'parcels.json'), encoding='utf-8') as f:
        parcels = json.load(f)
    with io.open(os.path.join(STATE, 'history_1450.json'), encoding='utf-8') as f:
        history = json.load(f)
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        pols = {p['id'] for p in json.load(f)}

    ids = set()
    for p in parcels['parcels']:
        ids.add(p['id'])
        if p['location'] not in locs:
            errors.append('地块 %s 引用了不存在的地点 %s' % (p['id'], p['location']))
        if p['polity'] not in pols:
            errors.append('地块 %s 引用了不存在的政体 %s' % (p['id'], p['polity']))
    if len(ids) != len(parcels['parcels']):
        errors.append('地块 ID 有重复')
    if len(parcels['parcels']) != len(locs):
        errors.append('地块数(%d)与地点数(%d)不一致'
                      % (len(parcels['parcels']), len(locs)))

    prev = ''
    seen = set()
    for ev in history['events']:
        if ev['id'] in seen:
            errors.append('事件 id 重复：%s' % ev['id'])
        seen.add(ev['id'])
        if not ev.get('date') or not isinstance(ev['date'], str):
            errors.append('事件 %s 缺日期' % ev['id'])
            continue
        if ev['date'] < prev:
            errors.append('事件未按日期排序：%s 在 %s 之后' % (ev['date'], prev))
        prev = ev['date']
        if ev['type'] == 'transfer':
            for loc in ev.get('parcels', []):
                if loc not in locs:
                    errors.append('事件 %s 引用了不存在的地点 %s' % (ev['id'], loc))
            if ev.get('to') not in pols and not ev.get('to', '').startswith('pol_player'):
                errors.append('事件 %s 的目标政体不存在：%s' % (ev['id'], ev.get('to')))
        elif ev['type'] == 'spawn':
            if 'polity' not in ev or 'color' not in ev:
                errors.append('事件 %s 缺 polity 或 color' % ev['id'])
        else:
            errors.append('事件 %s 类型未知：%s' % (ev['id'], ev['type']))

    # 每个政体至少有一个地块
    owned = {p['polity'] for p in parcels['parcels']}
    empty = sorted(pols - owned)
    if empty:
        errors.append('这些政体没有任何地块：%s' % ', '.join(empty[:5]))

    print('地块 %d，事件 %d，政体 %d' % (len(parcels['parcels']), len(history['events']), len(pols)))
    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors[:10]:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
