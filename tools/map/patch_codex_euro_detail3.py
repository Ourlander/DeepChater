# -*- coding: utf-8 -*-
"""补上全欧道路/河流/湖泊/二级省界的 addLines（上一版因断言失败没写入）。"""
import io
import os

D = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d'
p = os.path.join(D, 'layers.js')
s = io.open(p, encoding='utf-8').read()

anchor = 'addLines(cartography.rivers,0x376c7c,0.8,"rivers",null);'
assert anchor in s, '锚点未找到'
if 'eoroads' not in s.split('addLines(')[1] if len(s.split('addLines(')) > 1 else True:
    pass
if 'window.L1_ROADS' in s:
    print('已存在，跳过')
else:
    add = anchor + '''
    // ---- 全欧细节：行政区划 / 道路 / 河流 / 湖泊（DSH 数据）----
    if(window.L1_PROVINCES_LOD2){
      const p2=[];
      for(const pv of window.L1_PROVINCES_LOD2.provinces){
        const cell=pv.cell;
        if(!cell||cell.length<3)continue;
        for(let i=0;i<cell.length;i++){
          const a=cell[i],b=cell[(i+1)%cell.length];
          p2.push([a,b]);
        }
      }
      addLines(p2,0xe8d6a8,0.30,"provinces2",null);
    }
    if(window.L1_WATER){
      addLines(window.L1_WATER.rivers.map(r=>r.pts),0x7cc3da,0.9,"eorivers",null);
    }
    if(window.L1_LAKES10){
      addLines(window.L1_LAKES10.lakes.flatMap(l=>l.rings.map(r=>r.concat([r[0]]))),
        0x7cc3da,0.95,"eolakes",null);
    }
    if(window.L1_ROADS){
      const main=[],sec=[];
      for(const road of window.L1_ROADS.roads){
        (road.cls==="sec"?sec:main).push(road.pts);
      }
      addLines(main,0xe0bf85,0.9,"eoroads",null);
      addLines(sec,0xcaa877,0.65,"eoroads_sec",null);
    }'''
    s = s.replace(anchor, add, 1)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('已插入全欧细节 addLines')
