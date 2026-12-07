# -*- coding: utf-8 -*-
"""生成兵人系统的演示数据（审查器用）。

设计要点（用户已确认）：单位允许**野外任意位置**，所以不挂 road_id，
直接存经纬度 + 朝向；道路只影响移动速度，不限制位置。

产出 docs/大地图/审查器/units.js
"""
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', '大地图', '审查器', 'units.js')

# 每支队伍一条演示路径（经纬度折线），单位沿它来回走
ARMIES = [
    dict(id='unit_fi_1', side='pol_firenze', name='佛罗伦萨民兵', kind='infantry',
         strength=180, speed=26.0,
         path=[[11.25, 43.77], [11.10, 43.55], [10.95, 43.40], [11.05, 43.22]]),
    dict(id='unit_si_1', side='pol_siena', name='锡耶纳骑兵', kind='cavalry',
         strength=90, speed=40.0,
         path=[[11.33, 43.32], [11.15, 43.20], [10.98, 43.10], [11.05, 42.95]]),
    dict(id='unit_pi_1', side='pol_firenze', name='比萨守备', kind='garrison',
         strength=60, speed=12.0,
         path=[[10.40, 43.72], [10.45, 43.60], [10.55, 43.55]]),
    dict(id='unit_lu_1', side='pol_lucca', name='卢卡弩手', kind='ranged',
         strength=70, speed=30.0,
         path=[[10.50, 43.84], [10.65, 43.75], [10.75, 43.62]]),
]

KIND_ICON = {'infantry': 'inf', 'cavalry': 'cav', 'ranged': 'rng', 'garrison': 'gar'}


def main():
    units = []
    for a in ARMIES:
        pts = a['path']
        # 累计长度（度）
        segs = []
        total = 0.0
        for i in range(len(pts) - 1):
            dx = pts[i + 1][0] - pts[i][0]
            dy = pts[i + 1][1] - pts[i][1]
            d = math.hypot(dx * math.cos(math.radians(43)), dy)
            segs.append(d)
            total += d
        units.append(dict(
            id=a['id'], side=a['side'], name=a['name'],
            kind=a['kind'], icon=KIND_ICON.get(a['kind'], 'inf'),
            strength=a['strength'], speed=a['speed'],
            path=[[round(x, 4), round(y, 4)] for x, y in pts],
            length=round(total, 5),
            segs=[round(s, 5) for s in segs],
        ))

    doc = dict(
        note='兵人演示数据：单位允许野外任意位置，存经纬度与路径；road 只影响速度',
        contract=dict(
            id='单位唯一 id，稳定不可改',
            side='所属政体 id，对应 polities.json',
            pos='[lon, lat] 当前位置，野外任意点',
            heading='朝向角（度，0=北，顺时针）',
            kind='infantry / cavalry / ranged / garrison',
            strength='兵力，整数',
            path='可选：行进路径（经纬度折线），用于演示与 AI 寻路结果',
        ),
        units=units,
    )
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// 由 tools/map/build_units_demo.py 生成，勿手改\nwindow.UNITS = ')
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('已输出 units.js：%d 支单位' % len(units))
    return 0


if __name__ == '__main__':
    sys.exit(main())
