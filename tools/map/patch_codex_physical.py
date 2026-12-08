# -*- coding: utf-8 -*-
"""用真实地形图（Esri World Physical Map 重投影）替换程序化高程配色。

同时按用户反馈调整：
- 道路改成深棕、行省界改成冷灰蓝，两者不再混在一起
- 森林 shader 关掉（真实底图已含植被与水体）
"""
import io
import os

D = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d'


def patch_index():
    p = os.path.join(D, 'index.html')
    s = io.open(p, encoding='utf-8').read()

    if 'physical_lcc.jpg' not in s:
        anchor = 'const politicalAtlas=MapPoliticalLayers.makeAtlas(data,locate,world);'
        assert anchor in s
        s = s.replace(anchor,
                      'const physicalTexture=new THREE.TextureLoader().load("physical_lcc.jpg");\n'
                      'physicalTexture.colorSpace=THREE.SRGBColorSpace;\n'
                      'physicalTexture.anisotropy=8;\n'
                      + anchor, 1)

    # 材质换成真实底图
    old = ('const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({\n'
           '    vertexColors:true,roughness:1,metalness:0,polygonOffset:tile!==tiles[0],\n'
           '    polygonOffsetFactor:-1,polygonOffsetUnits:-1\n'
           '  }));')
    new = ('const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({\n'
           '    map:physicalTexture,vertexColors:false,roughness:1,metalness:0,polygonOffset:tile!==tiles[0],\n'
           '    polygonOffsetFactor:-1,polygonOffsetUnits:-1\n'
           '  }));\n'
           '  mesh.material.map=physicalTexture;mesh.material.needsUpdate=true;')
    if old in s:
        s = s.replace(old, new, 1)
    else:
        # 结构可能被压缩成一行，做宽松替换
        s = s.replace('vertexColors:true,roughness:1,metalness:0,',
                      'map:physicalTexture,vertexColors:false,roughness:1,metalness:0,', 1)

    # 森林强度归零（真实底图已带植被）
    s = s.replace('const forestWeight={value:0.75};', 'const forestWeight={value:0.0};')

    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('index.html：真实地形底图已接入，森林叠加关闭')


def patch_layers():
    p = os.path.join(D, 'layers.js')
    s = io.open(p, encoding='utf-8').read()

    # 行省界：冷灰蓝，避免与道路混淆
    s = s.replace('addLines(provinceSegments,0xf3dfab,0.28,"provinces"',
                  'addLines(provinceSegments,0x9fb4c9,0.34,"provinces"')
    s = s.replace('addLines(p2,0xe8d6a8,0.30,"provinces2"',
                  'addLines(p2,0xaec2d4,0.30,"provinces2"')
    s = s.replace('addLines(cartography.provinces.flatMap(p=>p.rings),0xf0deaf,0.55,"local"',
                  'addLines(cartography.provinces.flatMap(p=>p.rings),0x9fb4c9,0.6,"local"')

    # 道路：深棕
    s = s.replace('addLines(main,0xe0bf85,0.9,"eoroads",null);',
                  'addLines(main,0x7a4a22,0.95,"eoroads",null);')
    s = s.replace('addLines(sec,0xcaa877,0.65,"eoroads_sec",null);',
                  'addLines(sec,0x8a5c33,0.75,"eoroads_sec",null);')
    s = s.replace('addLines(cartography.roads.map(r=>r.pts),0xd5ac73,0.8,"roads"',
                  'addLines(cartography.roads.map(r=>r.pts),0x7a4a22,0.9,"roads"')

    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('layers.js：道路深棕、行省界冷灰蓝')


if __name__ == '__main__':
    patch_index()
    patch_layers()
