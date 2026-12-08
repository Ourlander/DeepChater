# -*- coding: utf-8 -*-
"""补两处：
1. layers.js 的可见性规则按真实文本替换（带 line.visible= 前缀与换行）
2. index.html 的片元着色器里真正采样森林贴图（之前只声明了 uniform）
"""
import io
import os

D = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d'

# ---------- layers.js ----------
p = os.path.join(D, 'layers.js')
s = io.open(p, encoding='utf-8').read()

old_vis = ('line.visible=kind==="borders"?settings.borders:\n'
           '          kind==="provinces"?settings.provinces&&distance<650&&distance>100:\n'
           '          kind==="local"?settings.provinces&&distance<100:\n'
           '          kind==="rivers"?distance<650:distance<65;')
new_vis = ('line.visible=kind==="borders"?settings.borders:\n'
           '          kind==="provinces"?settings.provinces&&distance<1500&&distance>80:\n'
           '          kind==="provinces2"?settings.provinces&&distance<260:\n'
           '          kind==="local"?settings.provinces&&distance<100:\n'
           '          kind==="rivers"?distance<650:\n'
           '          kind==="eorivers"?distance<1400:\n'
           '          kind==="eolakes"?distance<1600:\n'
           '          kind==="eoroads"?distance<950:\n'
           '          kind==="eoroads_sec"?distance<520:\n'
           '          distance<65;')
assert old_vis in s, '可见性规则仍未匹配'
s = s.replace(old_vis, new_vis, 1)

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('layers.js 可见性规则已更新')

# ---------- index.html：森林采样 ----------
p2 = os.path.join(D, 'index.html')
h = io.open(p2, encoding='utf-8').read()

anchor = '"\\ndiffuseColor.rgb=mix(diffuseColor.rgb,pow(pn.rgb,vec3(2.2)),pn.a*provinceNameWeight);");'
assert anchor in h, '未找到片元着色器锚点'

addition = ('"\\ndiffuseColor.rgb=mix(diffuseColor.rgb,pow(pn.rgb,vec3(2.2)),pn.a*provinceNameWeight);"\n'
            '      +"\\nvec4 forestSample=texture2D(forestTexture,vec2(politicalUv.x,1.0-politicalUv.y));"\n'
            '      +"\\nvec3 forested=diffuseColor.rgb*vec3(0.72,0.90,0.70);"\n'
            '      +"\\ndiffuseColor.rgb=mix(diffuseColor.rgb,forested,forestSample.a*forestWeight);");')

h = h.replace(anchor, addition, 1)

# 让 layers.update 能调森林强度：暴露到 window
if 'forestWeightRef' not in h:
    h = h.replace('const forestWeight={value:0.55};',
                  'const forestWeight={value:0.55};\nwindow.forestWeightRef=forestWeight;', 1)

io.open(p2, 'w', encoding='utf-8', newline='\n').write(h)
print('index.html 森林采样已注入')
