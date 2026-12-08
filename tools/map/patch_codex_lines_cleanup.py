# -*- coding: utf-8 -*-
"""删掉杂线，只留"行政区边界 + 主干道 + 水系"，并让各类线一眼可辨。

用户："把乱七八糟的线删了，保留行政区边界。各种线之间有区分"

删除：
- 1854 条乡间小道（track）
- 414 条次级道路（eoroads_sec）
- 托斯卡纳重复的道路/河流（已有全欧层，重复画会加深成一条粗线）

保留并区分：
- 国界：近黑绿，不透明（最重）
- 省界：冷灰蓝，细，随距离变淡
- 主干道：棕色
- 河流：蓝色
- 湖泊：蓝色描边
"""
import io
import os

p = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d\layers.js'
s = io.open(p, encoding='utf-8').read()

# 1) 删小道
s = s.replace('      if(RD.tracks) addLines(RD.tracks.map(t=>t.pts),0x9c7a52,0.7,"tracks",null);\n', '')

# 2) 删次级道路
s = s.replace('      addLines(sec,0x8a5c33,0.75,"eoroads_sec",null);\n', '')

# 3) 删托斯卡纳重复的道路/河流（全欧层已覆盖）
s = s.replace('    addLines(cartography.roads.map(r=>r.pts),0x7a4a22,0.9,"roads",p=>Boolean(ownerAt(p)));\n', '')
s = s.replace('    addLines(cartography.rivers,0x376c7c,0.8,"rivers",null);\n', '')

# 4) 统一配色/不透明度，强调区分
s = s.replace('addLines(provinceSegments,0x6f8296,0.42,"provinces"', 'addLines(provinceSegments,0x8fa6bd,0.40,"provinces"')
s = s.replace('addLines(p2,0x7d90a4,0.38,"provinces2"', 'addLines(p2,0x8fa6bd,0.34,"provinces2"')
s = s.replace('addLines(cartography.provinces.flatMap(p=>p.rings),0x9fb4c9,0.6,"local"',
              'addLines(cartography.provinces.flatMap(p=>p.rings),0x8fa6bd,0.55,"local"')
s = s.replace('addLines(main,0x7a4a22,0.95,"eoroads",null);', 'addLines(main,0x8a5a2e,0.9,"eoroads",null);')
s = s.replace('addLines(window.L1_WATER.rivers.map(r=>r.pts),0x7cc3da,0.9,"eorivers",null);',
              'addLines(window.L1_WATER.rivers.map(r=>r.pts),0x4f9cc0,0.85,"eorivers",null);')
s = s.replace('0x7cc3da,0.95,"eolakes",null);', '0x4f9cc0,0.8,"eolakes",null);')

# 5) 可见性：次级道路与小道已删，规则去掉
s = s.replace('          kind==="eoroads_sec"?distance<900:\n', '')
s = s.replace('          kind==="tracks"?distance<45:\n', '')

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('已删除小道/次级道路/重复层，并统一线型配色')
