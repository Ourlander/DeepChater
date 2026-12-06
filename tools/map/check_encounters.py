# -*- coding: utf-8 -*-
"""校验遭遇表并抽样估计遭遇频率。

用法：python tools/map/check_encounters.py
"""
import io
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data')
TERRAINS = ('plain', 'hill', 'mountain', 'coast', 'marsh', 'sea')
DANGERS = (1, 2, 3)
VALID_KINDS = {'neutral', 'trade', 'clergy', 'authority', 'hostile', 'beast', 'scene'}
VALID_OPTIONS = {'talk', 'help', 'trade', 'pay', 'fight', 'flee'}


def main():
    with io.open(os.path.join(DATA, 'encounters.json'), encoding='utf-8') as f:
        doc = json.load(f)

    errors = []
    tables = doc.get('tables', [])
    seen = set()

    for t in tables:
        key = (t.get('terrain'), t.get('danger'))
        if key in seen:
            errors.append('重复的表：%s' % (key,))
        seen.add(key)
        if t.get('terrain') not in TERRAINS:
            errors.append('%s 的地形非法：%s' % (t.get('id'), t.get('terrain')))
        if t.get('danger') not in DANGERS:
            errors.append('%s 的危险度非法：%s' % (t.get('id'), t.get('danger')))
        chance = t.get('chance_per_day')
        if not isinstance(chance, (int, float)) or not (0 < chance <= 1):
            errors.append('%s 的 chance_per_day 非法：%s' % (t.get('id'), chance))
        entries = t.get('entries') or []
        if not entries:
            errors.append('%s 没有条目' % t.get('id'))
        for e in entries:
            if e.get('kind') not in VALID_KINDS:
                errors.append('%s/%s 的 kind 非法：%s' % (t.get('id'), e.get('id'), e.get('kind')))
            w = e.get('weight')
            if not isinstance(w, (int, float)) or w <= 0:
                errors.append('%s/%s 的 weight 非法：%s' % (t.get('id'), e.get('id'), w))
            pmin, pmax = e.get('party_min'), e.get('party_max')
            if not (isinstance(pmin, int) and isinstance(pmax, int) and 0 <= pmin <= pmax):
                errors.append('%s/%s 的人数区间非法' % (t.get('id'), e.get('id')))
            opts = e.get('options') or []
            if not opts:
                errors.append('%s/%s 没有处理方式' % (t.get('id'), e.get('id')))
            for o in opts:
                if o not in VALID_OPTIONS:
                    errors.append('%s/%s 的选项非法：%s' % (t.get('id'), e.get('id'), o))

    # 覆盖度：6×3 张表都要有
    for terrain in TERRAINS:
        for danger in DANGERS:
            if (terrain, danger) not in seen:
                errors.append('缺少表：%s 危险度 %d' % (terrain, danger))

    print('表 %d 张，覆盖 %d/%d' % (len(tables), len(seen), len(TERRAINS) * len(DANGERS)))

    # 抽样：每种地形+危险度模拟 2000 天
    rng = random.Random(1450)
    print('\n%-10s %6s %8s %8s %s' % ('地形', '危险', '概率/天', '模拟/天', '最常见'))
    for t in sorted(tables, key=lambda x: (x['terrain'], x['danger'])):
        n_days = 2000
        hits = 0
        counts = {}
        for _ in range(n_days):
            if rng.random() < t['chance_per_day']:
                hits += 1
                total = sum(e['weight'] for e in t['entries'])
                roll = rng.random() * total
                acc = 0.0
                for e in t['entries']:
                    acc += e['weight']
                    if roll <= acc:
                        counts[e['name_zh']] = counts.get(e['name_zh'], 0) + 1
                        break
        top = max(counts.items(), key=lambda kv: kv[1])[0] if counts else '—'
        print('%-10s %6d %8.3f %8.2f %s' % (t['terrain'], t['danger'],
                                            t['chance_per_day'], hits / n_days, top))

    if errors:
        print('\n错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('\n错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
