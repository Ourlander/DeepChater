# -*- coding: utf-8 -*-
"""行政区划线去杂：只保留城市周边有内容的省格，空地块不画线。

用户反馈："城市周围的行政区划线太乱太杂，一些没有东西的地块也有线就不应该，可以隐藏嘛"

做法：
1. 省格边界按"到最近城市距离"过滤：一级省格 >60 km、二级省格 >40 km 直接跳过
2. 可见距离收紧：一级省界 1500 → 900，二级 260 → 200
3. 透明度略降，避免压住地形
"""
import io
import os

p = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d\layers.js'
s = io.open(p, encoding='utf-8').read()

# 1) 加一个"到最近城市距离"的辅助函数（放在 cities 合并之后）
anchor = 'function ownerAt(p){'
helper = '''// 到最近城市的距离（度）：用来判断这块地有没有"内容"
    function nearestCityDeg(lon,lat){
      let best=99;
      for(const c of cities){
        const d=Math.hypot((c.lon-lon)*0.73,c.lat-lat);
        if(d<best)best=d;
      }
      return best;
    }
    function ownerAt(p){'''
assert anchor in s, 'ownerAt 未找到'
if 'nearestCityDeg' not in s:
    s = s.replace(anchor, helper, 1)

# 2) 一级省格过滤
old1 = '''      for(let i=0;i<cell.length;i++){
        const a=cell[i],b=cell[(i+1)%cell.length];
        const midpoint=locate((a[0]+b[0])/2,(a[1]+b[1])/2);
        if(ownerAt(midpoint)?.id===p.pol)provinceSegments.push([a,b]);
      }'''
new1 = '''      if(nearestCityDeg(
        cell.reduce((s,v)=>s+v[0],0)/cell.length,
        cell.reduce((s,v)=>s+v[1],0)/cell.length)>0.55)continue;   // >约 60 km 无城市 → 不画
      for(let i=0;i<cell.length;i++){
        const a=cell[i],b=cell[(i+1)%cell.length];
        const midpoint=locate((a[0]+b[0])/2,(a[1]+b[1])/2);
        if(ownerAt(midpoint)?.id===p.pol)provinceSegments.push([a,b]);
      }'''
assert old1 in s, '一级省格循环未找到'
s = s.replace(old1, new1, 1)

# 3) 二级省格过滤
old2 = '''      for(const pv of window.L1_PROVINCES_LOD2.provinces){
        const cell=pv.cell;
        if(!cell||cell.length<3)continue;
        for(let i=0;i<cell.length;i++){
          const a=cell[i],b=cell[(i+1)%cell.length];
          p2.push([a,b]);
        }
      }'''
new2 = '''      for(const pv of window.L1_PROVINCES_LOD2.provinces){
        const cell=pv.cell;
        if(!cell||cell.length<3)continue;
        const cx=cell.reduce((s,v)=>s+v[0],0)/cell.length;
        const cy=cell.reduce((s,v)=>s+v[1],0)/cell.length;
        if(nearestCityDeg(cx,cy)>0.36)continue;                     // >约 40 km 无城市 → 不画
        for(let i=0;i<cell.length;i++){
          const a=cell[i],b=cell[(i+1)%cell.length];
          p2.push([a,b]);
        }
      }'''
assert old2 in s, '二级省格循环未找到'
s = s.replace(old2, new2, 1)

# 4) 可见距离收紧 + 透明度
s = s.replace('kind==="provinces"?settings.provinces&&distance<1500&&distance>80:',
              'kind==="provinces"?settings.provinces&&distance<900&&distance>80:')
s = s.replace('kind==="provinces2"?settings.provinces&&distance<260:',
              'kind==="provinces2"?settings.provinces&&distance<200:')
s = s.replace('addLines(provinceSegments,0x9fb4c9,0.34,"provinces"',
              'addLines(provinceSegments,0x9fb4c9,0.26,"provinces"')
s = s.replace('addLines(p2,0xaec2d4,0.30,"provinces2"',
              'addLines(p2,0xaec2d4,0.24,"provinces2"')

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('省界已按"有无城市"过滤，可见距离收紧')
