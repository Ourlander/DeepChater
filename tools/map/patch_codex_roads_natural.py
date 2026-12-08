# -*- coding: utf-8 -*-
"""接入自然化路网：按地形弯曲的道路 + 乡间小道。"""
import io
import os

D = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d'


def patch_index():
    p = os.path.join(D, 'index.html')
    s = io.open(p, encoding='utf-8').read()
    if 'l1_roads_natural.js' not in s:
        s = s.replace('<script src="../l1_roads.js?v=9"></script>',
                      '<script src="../l1_roads.js?v=9"></script>\n'
                      '<script src="../l1_roads_natural.js?v=1"></script>')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('index.html：已加载自然化路网')


def patch_layers():
    p = os.path.join(D, 'layers.js')
    s = io.open(p, encoding='utf-8').read()

    old = '''    if(window.L1_ROADS){
      const main=[],sec=[];
      for(const road of window.L1_ROADS.roads){
        (road.cls==="sec"?sec:main).push(road.pts);
      }
      addLines(main,0x7a4a22,0.95,"eoroads",null);
      addLines(sec,0x8a5c33,0.75,"eoroads_sec",null);
    }'''
    new = '''    const RD = window.L1_ROADS_NATURAL || window.L1_ROADS;
    if(RD){
      const main=[],sec=[];
      for(const road of RD.roads){
        (road.cls==="sec"?sec:main).push(road.pts);
      }
      addLines(main,0x7a4a22,0.95,"eoroads",null);
      addLines(sec,0x8a5c33,0.75,"eoroads_sec",null);
      if(RD.tracks) addLines(RD.tracks.map(t=>t.pts),0x9c7a52,0.7,"tracks",null);
    }'''
    assert old in s, '道路块未找到'
    s = s.replace(old, new, 1)

    s = s.replace('kind==="eoroads_sec"?distance<900:',
                  'kind==="eoroads_sec"?distance<900:\n          kind==="tracks"?distance<45:')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('layers.js：自然路网 + 小道已接入')


if __name__ == '__main__':
    patch_index()
    patch_layers()
