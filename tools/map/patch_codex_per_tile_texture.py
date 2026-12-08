# -*- coding: utf-8 -*-
"""把分块贴图绑到各自地形块：每块用自己的 drape 图，保留几何体自带 0..1 UV。"""
import io

p = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d\index.html'
s = io.open(p, encoding='utf-8').read()

if 'drape_europe.jpg' not in s:
    anchor = 'const politicalAtlas=MapPoliticalLayers.makeAtlas(data,locate,world);'
    assert anchor in s
    loaders = '''const drapeLoader=new THREE.TextureLoader();
const drapes=["drape_europe.jpg","drape_italy.jpg","drape_lazio.jpg","drape_flanders.jpg"]
  .map(src=>{const t=drapeLoader.load(src);t.colorSpace=THREE.SRGBColorSpace;
    t.anisotropy=8;t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;return t;});
'''
    s = s.replace(anchor, loaders + anchor, 1)

# 材质：按 tile 顺序取对应贴图
old = ('const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({\n'
       '    vertexColors:true,roughness:1,metalness:0,polygonOffset:tile!==tiles[0],\n'
       '    polygonOffsetFactor:-1,polygonOffsetUnits:-1\n'
       '  }));')
new = ('const ti=tiles.indexOf(tile);\n'
       '  const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({\n'
       '    map:drapes[ti]||drapes[0],vertexColors:false,roughness:1,metalness:0,\n'
       '    polygonOffset:tile!==tiles[0],polygonOffsetFactor:-1,polygonOffsetUnits:-1\n'
       '  }));')
if old in s:
    s = s.replace(old, new, 1)
else:
    s = s.replace('vertexColors:true,roughness:1,metalness:0,',
                  'map:drapes[(tiles||[]).indexOf(tile)]||drapes[0],vertexColors:false,roughness:1,metalness:0,', 1)

# 森林叠加关掉（卫星底图已有植被）
s = s.replace('const forestWeight={value:0.75};', 'const forestWeight={value:0.0};')
s = s.replace('const forestWeight={value:0.55};', 'const forestWeight={value:0.0};')

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('分块贴图绑定完成')
