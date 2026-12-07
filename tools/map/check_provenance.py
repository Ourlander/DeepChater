# -*- coding: utf-8 -*-
"""校验政体边界的来源清单（polity_sources.json）。

检查：
  1. 每个政体都有来源条目，且没有多余条目
  2. historical 条目：年份在数据集里存在、要素名能在该年份数据中找到
  3. approximate 条目：有方法与可信度标签

用法：python tools/map/check_provenance.py
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
HIST_DIR = os.path.join(ROOT, 'tools', 'map', 'source', 'historical')

errors = []
warn = []


def main():
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        polities = {p['id'] for p in json.load(f)}
    path = os.path.join(DATA, 'polity_sources.json')
    if not os.path.exists(path):
        print('✗ 缺少 polity_sources.json，先跑 build_historical_political.py')
        return 1
    with io.open(path, encoding='utf-8') as f:
        sources = json.load(f).get('polities', {})

    missing = sorted(polities - set(sources))
    extra = sorted(set(sources) - polities)
    if missing:
        errors.append('这些政体没有来源条目：%s' % ', '.join(missing[:6]))
    if extra:
        errors.append('来源清单里有不存在的政体：%s' % ', '.join(extra[:6]))

    # 载入各数据集的要素名
    names = {}
    for year in (1400, 1492):
        p = os.path.join(HIST_DIR, 'world_%d.geojson' % year)
        if not os.path.exists(p):
            warn.append('缺少 %d 年数据，跳过该年份的要素核对' % year)
            continue
        with io.open(p, encoding='utf-8') as f:
            root = json.load(f)
        names[(year, 'historical-basemaps')] = {str(ft['properties'].get('NAME') or '')
                                                for ft in root['features']}

    lindat = os.path.join(HIST_DIR, 'lindat_political_1500.geojson')
    if os.path.exists(lindat):
        with io.open(lindat, encoding='utf-8') as f:
            root = json.load(f)
        ns = set()
        for ft in root['features']:
            for key in ('L3', 'L4'):
                v = ft['properties'].get(key)
                if v:
                    ns.add(str(v).strip())
        names[(1500, 'lindat-1450-1500')] = ns
    else:
        warn.append('缺少 LINDAT 数据集，跳过该数据集核对')

    n_hist = n_approx = 0
    for pid, s in sources.items():
        if s.get('boundary') == 'historical':
            n_hist += 1
            year = s.get('year')
            feat = s.get('feature')
            ds = s.get('dataset', 'historical-basemaps')
            key = (year, ds)
            if key not in names:
                errors.append('%s 的数据集/年份组合不在已加载数据里：%s %s' % (pid, ds, year))
                continue
            if feat not in names[key]:
                errors.append('%s 的要素 %r 在 %s(%s) 里找不到' % (pid, feat, ds, year))
            if s.get('confidence') != '史料':
                warn.append('%s 标为 historical 但可信度是 %s' % (pid, s.get('confidence')))
        elif s.get('boundary') == 'approximate':
            n_approx += 1
            if not s.get('method'):
                errors.append('%s 是近似但没有写方法' % pid)
            if s.get('confidence') == '史料':
                errors.append('%s 是近似却标成史料' % pid)
        else:
            errors.append('%s 的 boundary 取值非法：%s' % (pid, s.get('boundary')))

    print('政体 %d，来源条目 %d（史料 %d / 近似 %d）' % (len(polities), len(sources), n_hist, n_approx))
    if warn:
        print('警告 %d 条：' % len(warn))
        for w in warn[:8]:
            print('  !', w)
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
