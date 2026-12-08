# -*- coding: utf-8 -*-
"""加区域高清贴图 overlay：法国（巴黎盆地）等区域近景清晰。

做法：不改 Codex 的地形分块，另挂一层贴地网格（采样 groundAt）贴高清单区贴图，
polygonOffset 压在地形上方，避免 z-fighting。
"""
import io

p = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d\index.html'
s = io.open(p, encoding='utf-8').read()

if 'overlayMeshes' in s:
    print('已存在 overlay 代码，跳过')
else:
    anchor = 'const politicalAtlas=MapPoliticalLayers.makeAtlas(data,locate,world);'
    assert anchor in s
    code = '''const overlayDefs=[
  {rect:[0.3168,0.4906,0.3887,0.6220],src:"drape_france.jpg"}
];
const overlayMeshes=[];
function buildOverlays(){
  for(const od of overlayDefs){
    const tex=new THREE.TextureLoader().load(od.src);
    tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=8;
    const [u0,v0,u1,v1]=od.rect;
    const w=(u1-u0)*data.worldWidth,h=(v1-v0)*data.worldHeight;
    const geo=new THREE.PlaneGeometry(w,h,128,128);geo.rotateX(-Math.PI/2);
    const cx=((u0+u1)/2-0.5)*data.worldWidth,cz=((v0+v1)/2-0.5)*data.worldHeight;
    const pos=geo.attributes.position;
    for(let i=0;i<pos.count;i++){
      pos.setY(i,groundAt(cx+pos.getX(i),cz+pos.getZ(i))+0.05);
    }
    geo.computeVertexNormals();
    const m=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({
      map:tex,roughness:1,metalness:0,
      polygonOffset:true,polygonOffsetFactor:-6,polygonOffsetUnits:-6
    }));
    m.position.set(cx,0,cz);
    scene.add(m);overlayMeshes.push(m);
  }
}
setTimeout(buildOverlays,1200);
'''
    s = s.replace(anchor, code + anchor, 1)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('已加入区域 overlay（法国）')
