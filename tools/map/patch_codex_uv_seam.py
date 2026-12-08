# -*- coding: utf-8 -*-
"""修地形贴图接缝：给每个地形瓦片的几何体写入"全画布 UV"。

之前直接用了 PlaneGeometry 自带的 0..1 UV，导致每块瓦片都把整张地形图缩进去，
瓦片边界出现亮暗断层。现在按瓦片 rect 把 UV 映射到全画布坐标（v 需翻转）。
"""
import io

p = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d\index.html'
s = io.open(p, encoding='utf-8').read()

old = ('  const positions=geo.attributes.position,colors=new Float32Array(positions.count*3);\n'
       '  for(let i=0;i<positions.count;i++){')
new = ('  const positions=geo.attributes.position,colors=new Float32Array(positions.count*3);\n'
       '  const uvs=new Float32Array(positions.count*2);\n'
       '  for(let i=0;i<positions.count;i++){')
assert old in s, '几何循环未找到'
s = s.replace(old, new, 1)

# 在循环里记录 uv（v 翻转，匹配 flipY 的贴图）
old2 = '    const v=r[1]+Math.floor(i/tile.w)/(tile.h-1)*(r[3]-r[1]);'
new2 = ('    const v=r[1]+Math.floor(i/tile.w)/(tile.h-1)*(r[3]-r[1]);\n'
        '    uvs[i*2]=u;uvs[i*2+1]=1-v;')
assert old2 in s, 'uv 计算点未找到'
s = s.replace(old2, new2, 1)

# 循环结束后写入 uv 属性
old3 = '  geo.computeVertexNormals();\n  const mesh=new THREE.Mesh(geo,'
new3 = ('  geo.setAttribute("uv",new THREE.BufferAttribute(uvs,2));\n'
        '  geo.computeVertexNormals();\n  const mesh=new THREE.Mesh(geo,')
assert old3 in s, 'computeVertexNormals 未找到'
s = s.replace(old3, new3, 1)

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('已写入全画布 UV')
