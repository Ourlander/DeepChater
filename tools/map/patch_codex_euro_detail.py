# -*- coding: utf-8 -*-
"""把全欧细节接进 Codex 的 3D 地图：行政区划、道路、河流、湖泊、森林。

用户要求：托斯卡纳细节明显多于其他地区；其他地区起码要有行政区划、道路、森林河流。

做法（不动他的渲染架构）：
1. 加载 DSH 的全欧数据：L1_ROADS / L1_WATER / L1_LAKES10 / L1_PROVINCES_LOD2
2. 复用他的 addLines（贴地采样 + 归属裁剪）画道路、河流、湖岸、二级省界
3. 按视距控制可见性：省界最远、河流次之、道路与二级省界较近
4. 森林用他的 shader 注入：world uv 采样 forest_1450.png，按绿色压暗
"""
import io
import os

D = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d'


def patch_index():
    p = os.path.join(D, 'index.html')
    s = io.open(p, encoding='utf-8').read()

    # 1) 载入全欧数据
    if 'l1_roads.js' not in s:
        s = s.replace('<script src="../l2_vectors.js"></script>',
                      '<script src="../l1_roads.js"></script>\n'
                      '<script src="../l1_water.js"></script>\n'
                      '<script src="../l1_lakes_10m.js"></script>\n'
                      '<script src="../l1_provinces_lod2.js"></script>\n'
                      '<script src="../l2_vectors.js"></script>')

    # 2) 森林贴图与 uniform
    if 'forestTexture' not in s:
        anchor = 'const politicalAtlas=MapPoliticalLayers.makeAtlas(data,locate,world);'
        assert anchor in s
        s = s.replace(anchor,
                      'const forestTexture=new THREE.TextureLoader().load('
                      '"../../art/forest_1450.png");\n'
                      'forestTexture.colorSpace=THREE.SRGBColorSpace;\n'
                      'const forestWeight={value:0.55};\n'
                      + anchor, 1)

        # shader 注入
        s = s.replace("shader.uniforms.politicalEnabled=politicalEnabled;",
                      "shader.uniforms.politicalEnabled=politicalEnabled;\n"
                      "    shader.uniforms.forestTexture={value:forestTexture};\n"
                      "    shader.uniforms.forestWeight=forestWeight;")
        s = s.replace('"varying vec2 politicalUv;\\nuniform sampler2D countryNameTexture;',
                      '"varying vec2 politicalUv;\\nuniform sampler2D forestTexture;\\n'
                      'uniform float forestWeight;\\nuniform sampler2D countryNameTexture;')
        s = s.replace('#include <color_fragment>")',
                      '#include <color_fragment>")')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('index.html：数据与森林贴图已接入')


def patch_layers():
    p = os.path.join(D, 'layers.js')
    s = io.open(p, encoding='utf-8').read()

    anchor = 'addLines(cartography.rivers,0x376c7c,0.8,"rivers",null);'
    assert anchor in s, '未找到 rivers 行'

    add = anchor + '''
    // ---- 全欧细节：道路 / 河流 / 湖泊 / 二级省界（DSH 数据）----
    if(window.L1_ROADS){
      const main=[],sec=[];
      for(const road of window.L1_ROADS.roads){
        (road.cls==="sec"?sec:main).push(road.pts);
      }
      addLines(main,0xd9b478,0.72,"eoroads",p=>Boolean(ownerAt(p)));
      addLines(sec,0xc4a270,0.5,"eoroads_sec",p=>Boolean(ownerAt(p)));
    }
    if(window.L1_WATER){
      addLines(window.L1_WATER.rivers.map(r=>r.pts),0x3f7385,0.72,"eorivers",null);
    }
    if(window.L1_LAKES10){
      addLines(window.L1_LAKES10.lakes.flatMap(l=>l.rings.map(r=>r.concat([r[0]]))),
        0x3f7385,0.85,"eolakes",null);
    }
    if(window.L1_PROVINCES_LOD2){
      const p2=[];
      for(const pv of window.L1_PROVINCES_LOD2.provinces){
        const cell=pv.cell;
        if(!cell||cell.length<3)continue;
        for(let i=0;i<cell.length;i++){
          const a=cell[i],b=cell[(i+1)%cell.length];
          const mid=locate((a[0]+b[0])/2,(a[1]+b[1])/2);
          if(ownerAt(mid)?.id===pv.pol)p2.push([a,b]);
        }
      }
      addLines(p2,0xe8d6a8,0.26,"provinces2",p=>Boolean(ownerAt(p)));
    }'''
    s = s.replace(anchor, add, 1)

    # 可见距离规则
    old_vis = ('kind==="provinces"?settings.provinces&&distance<650&&distance>100:'
               'kind==="local"?settings.provinces&&distance<100:'
               'kind==="rivers"?distance<650:distance<65;')
    new_vis = ('kind==="provinces"?settings.provinces&&distance<1500&&distance>80:'
               'kind==="provinces2"?settings.provinces&&distance<260:'
               'kind==="local"?settings.provinces&&distance<100:'
               'kind==="rivers"?distance<650:'
               'kind==="eorivers"?distance<1400:'
               'kind==="eolakes"?distance<1600:'
               'kind==="eoroads"?distance<950:'
               'kind==="eoroads_sec"?distance<520:'
               'distance<65;')
    assert old_vis in s, '未找到可见性规则'
    s = s.replace(old_vis, new_vis, 1)

    # 森林强度随视距：远看淡，近看强
    old_upd = 'function update(){'
    s = s.replace(old_upd,
                  'function update(){\n'
                  '      if(window.forestWeightRef)window.forestWeightRef.value=\n'
                  '        getDistance()>1200?0.35:(getDistance()>400?0.5:0.62);',
                  1)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('layers.js：全欧道路/河流/湖泊/二级省界与森林强度已接入')


if __name__ == '__main__':
    patch_index()
    patch_layers()
