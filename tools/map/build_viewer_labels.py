# -*- coding: utf-8 -*-
"""生成审查器用的标签数据（矢量叠加，随缩放分级显示）。

图片里的文字是烘焙进去的，缩小就糊。审查器改为在图片上叠加 HTML 标签：
位置用 map_norm，字号与可见性随当前视野换算。

产出 docs/大地图/审查器/labels.js
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data')
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'labels.js')

# 类型 -> 开始显示的视野宽度（公里）。视野比它更宽时隐藏。
VISIBLE_KM = {
    'capital': 400.0,
    'city': 400.0,
    'town': 150.0,
    'castle': 150.0,
    'port': 150.0,
    'village': 70.0,
}


def main():
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = json.load(f)

    rows = []
    for l in locs:
        mn = l.get('map_norm')
        if not mn:
            continue
        t = l['type']
        rows.append(dict(
            id=l['id'],
            n=l['name_zh'],
            x=round(mn[0], 5),
            y=round(mn[1], 5),
            t=t,
            km=VISIBLE_KM.get(t, 120.0),
            r=1 if t in ('capital', 'city') else 0,   # 是否高优先级
        ))

    rows.sort(key=lambda r: (-r['r'], r['t'] != 'capital', r['id']))
    body = json.dumps(rows, ensure_ascii=False, separators=(',', ':'))
    text = ('// 由 tools/map/build_viewer_labels.py 生成，勿手改\n'
            'window.MAP_LABELS = ' + body + ';\n')
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('已输出 labels.js：%d 个地点' % len(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main())
