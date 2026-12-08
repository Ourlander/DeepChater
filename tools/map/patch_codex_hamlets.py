# -*- coding: utf-8 -*-
"""给非托斯卡纳地区铺聚落小模型（用户批准）。

现状：只有托斯卡纳 87 个"地方聚落"在近距离（<90）显示模型，欧洲其余地方只有 172 个城市，
视觉上密度差一大截。

做法：
1. 复用 DSH 的 3410 个匿名小聚落点（l1_hamlets.js，按省格代表点生成，非史料）
   —— 用 InstancedMesh 画最简单的小屋集群，两个 draw call，不拖性能
2. 城市模型可见距离分级：首都 <420、城市/港口/城镇 <200、村落 <120
3. 小聚落只在 <45 距离显示（很远时看不到，避免噪点）
"""
import io
import os

D = r'F:\文艺复兴游戏开发\docs\大地图\审查器\codex-map3d'


def patch_index():
    p = os.path.join(D, 'index.html')
    s = io.open(p, encoding='utf-8').read()

    if 'l1_hamlets.js' not in s:
        s = s.replace('<script src="../l1_provinces_lod2.js?v=9"></script>',
                      '<script src="../l1_hamlets.js"></script>\n'
                      '<script src="../l1_provinces_lod2.js?v=9"></script>')

    # 传 groundAt 给聚落模块
    s = s.replace('MapSettlementModels.create(cartography.cities,locate,scene,campaign.fogMaterial)',
                  'MapSettlementModels.create(cartography.cities,locate,scene,campaign.fogMaterial,groundAt)')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('index.html：已挂载 l1_hamlets.js 与 groundAt')


def patch_settlements():
    p = os.path.join(D, 'settlements.js')
    s = io.open(p, encoding='utf-8').read()

    # 1) 接收 groundAt
    s = s.replace('function create(cities,locate,scene,fogMaterial=()=>{}){',
                  'function create(cities,locate,scene,fogMaterial=()=>{},groundAt=()=>0){')

    # 2) 城市可见距离分级
    old_vis = ('g.visible=enabled&&known(g.position.x,g.position.z)&&distance<160'
               '&&(!c.local||distance<90)&&frustum.containsPoint(g.position);')
    new_vis = ('const limit=c.local?90:(c.t==="capital"?420:c.t==="village"?120:200);'
               'g.visible=enabled&&known(g.position.x,g.position.z)&&distance<limit'
               '&&frustum.containsPoint(g.position);')
    assert old_vis in s, '城市可见性规则未找到'
    s = s.replace(old_vis, new_vis, 1)

    # 3) 小聚落：InstancedMesh（两批：墙 + 屋顶）
    anchor = '    const frustum=new THREE.Frustum(),matrix=new THREE.Matrix4();'
    hamlet = '''    // ---- 匿名小聚落（非托斯卡纳地区的密度补充）----
    let hamletWall=null,hamletRoof=null,hamletTotal=0;
    if(window.L1_HAMLETS&&window.L1_HAMLETS.places){
      const pts=window.L1_HAMLETS.places;
      hamletTotal=pts.length;
      const wallGeo=new THREE.BoxGeometry(0.55,0.34,0.7);
      const roofGeo=new THREE.ConeGeometry(0.44,0.26,4);
      const wallMat=new THREE.MeshStandardMaterial({color:0xb2ac96,roughness:1});
      const roofMat=new THREE.MeshStandardMaterial({color:0x7d5a4a,roughness:0.95});
      fogMaterial(wallMat);fogMaterial(roofMat);
      hamletWall=new THREE.InstancedMesh(wallGeo,wallMat,pts.length);
      hamletRoof=new THREE.InstancedMesh(roofGeo,roofMat,pts.length);
      hamletWall.instanceMatrix.setUsage(THREE.StaticDrawUsage);
      hamletRoof.instanceMatrix.setUsage(THREE.StaticDrawUsage);
      const m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler();
      for(let i=0;i<pts.length;i++){
        const p=locate(pts[i][0],pts[i][1]);
        const y=groundAt(p.x,p.z);
        e.set(0,(pts[i][0]+pts[i][1])*0.7,0);q.setFromEuler(e);
        m.compose(new THREE.Vector3(p.x,y+0.17,p.z),q,new THREE.Vector3(1,1,1));
        hamletWall.setMatrixAt(i,m);
        m.compose(new THREE.Vector3(p.x,y+0.42,p.z),q,new THREE.Vector3(1,1,1));
        hamletRoof.setMatrixAt(i,m);
      }
      hamletWall.instanceMatrix.needsUpdate=true;
      hamletRoof.instanceMatrix.needsUpdate=true;
      hamletWall.visible=false;hamletRoof.visible=false;
      scene.add(hamletWall);scene.add(hamletRoof);
    }

    const frustum=new THREE.Frustum(),matrix=new THREE.Matrix4();'''
    assert anchor in s
    s = s.replace(anchor, hamlet, 1)

    # 4) update 里控制小聚落显隐
    old_ret = '        }\n      },\n      state:'
    new_ret = '''        }
        const hamletOn=enabled&&distance<45;
        if(hamletWall){hamletWall.visible=hamletOn;hamletRoof.visible=hamletOn;}
      },
      state:'''
    assert old_ret in s, 'update 收尾未找到'
    s = s.replace(old_ret, new_ret, 1)

    # 5) state 增加小聚落数
    s = s.replace('state:()=>({total:entries.length,visible,variants:Object.keys(prototypes).length})',
                  'state:()=>({total:entries.length,visible,variants:Object.keys(prototypes).length,'
                  'hamlets:hamletTotal,hamletVisible:Boolean(hamletWall&&hamletWall.visible)})')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('settlements.js：小聚落 InstancedMesh 与城市分级可见性已接入')


if __name__ == '__main__':
    patch_index()
    patch_settlements()
