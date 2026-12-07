# -*- coding: utf-8 -*-
"""在 Codex 的 3D 原型基础上补齐两处缺陷：
1. 城市缺失：欧洲视图只显示首都（1 个标签）→ 改为按 tier 分级显示
2. 地形不明显：垂直夸张 2.2 → 3.6，加强日照、降低环境光，起伏更清楚

改动文件（Codex 已声明本轮范围释放）：
  codex-map3d/city-tiers.js   新增，id → tier
  codex-map3d/index.html      EXAGGERATION、灯光、HUD 文案
  codex-map3d/layers.js       城市标签显示条件
"""
import io
import json
import os

ROOT = r'F:\文艺复兴游戏开发'
V = os.path.join(ROOT, 'docs', '大地图', '审查器')
D = os.path.join(V, 'codex-map3d')
DOS = os.path.join(ROOT, 'docs', '大地图', '数据', '3D地图资料')

# ---------- 1) city-tiers.js ----------
with io.open(os.path.join(DOS, 'cities_ranked.json'), encoding='utf-8') as f:
    ranked = json.load(f)['cities']
tiers = {c['id']: c['tier'] for c in ranked}
with io.open(os.path.join(D, 'city-tiers.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 由 tools/map/build_3d_map_dossier.py 生成；tier 0 首都 / 1 重要 / 2 一般 / 3 小城\n')
    f.write('window.CITY_TIERS = ')
    json.dump(tiers, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')

# ---------- 2) index.html ----------
p = os.path.join(D, 'index.html')
s = io.open(p, encoding='utf-8').read()

if 'city-tiers.js' not in s:
    s = s.replace('<script src="../l1_cities.js"></script>',
                  '<script src="../l1_cities.js"></script>\n<script src="city-tiers.js"></script>')

s = s.replace('const EXAGGERATION=2.2;', 'const EXAGGERATION=3.6;')
s = s.replace('地形高度 ×2.2', '地形高度 ×3.6')
s = s.replace('new THREE.HemisphereLight(0xf6f3df,0x58604b,0.85)',
              'new THREE.HemisphereLight(0xf6f3df,0x4a5340,0.62)')
s = s.replace('new THREE.DirectionalLight(0xfff4d8,0.75)',
              'new THREE.DirectionalLight(0xfff4d8,1.15)')

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)

# ---------- 3) layers.js：按 tier 分级显示城市 ----------
p2 = os.path.join(D, 'layers.js')
s2 = io.open(p2, encoding='utf-8').read()

old_rule = 'settings.cities&&(!city.local||distance<120)&&(city.t==="capital"||distance<650);'
new_rule = ('settings.cities&&(!city.local||distance<120)&&'
            '(city.t==="capital"||distance<650||distance<tierDistance(city));')
assert old_rule in s2, '城市显示规则未找到'
s2 = s2.replace(old_rule, new_rule, 1)

old_label = 'const item=label(symbol+" "+c.n,p.x,p.z,"city",{city:c,priority:c.t==="capital"?1:3});'
new_label = ('const tier=(window.CITY_TIERS&&window.CITY_TIERS[c.id]!=null)?window.CITY_TIERS[c.id]:3;\n'
             '      const item=label(symbol+" "+c.n,p.x,p.z,"city",{city:c,'
             'priority:c.t==="capital"?1:tier+1,tier});')
assert old_label in s2, '城市标签创建未找到'
s2 = s2.replace(old_label, new_label, 1)

# 插入 tierDistance 定义（放在 update 之前）
anchor = 'function update(){'
helper = ('// tier 决定"多远还能看见"：tier1 重要城市 2000、tier2 1100、tier3 650\n'
          '    function tierDistance(city){\n'
          '      const t=(window.CITY_TIERS&&window.CITY_TIERS[city.id]!=null)?window.CITY_TIERS[city.id]:3;\n'
          '      return t===0?Infinity:t===1?2000:t===2?1100:650;\n'
          '    }\n'
          '    function update(){')
assert anchor in s2
s2 = s2.replace(anchor, helper, 1)

io.open(p2, 'w', encoding='utf-8', newline='\n').write(s2)
print('已生成 city-tiers.js，并修改 index.html / layers.js')
print('tier 分布：', {t: sum(1 for v in tiers.values() if v == t) for t in (0, 1, 2, 3)})
