/* Original symbolic campaign-map meshes, not full-size explorable buildings. */
window.MapSettlementModels=(()=>{
  function create(cities,locate,scene,fogMaterial=()=>{},groundAt=()=>0){
    const stone=new THREE.MeshStandardMaterial({color:0xb9b6a0,roughness:1});
    const roof=new THREE.MeshStandardMaterial({color:0x8b5145,roughness:0.95});
    const timber=new THREE.MeshStandardMaterial({color:0x655c46,roughness:1});
    const dark=new THREE.MeshStandardMaterial({color:0x343a33,roughness:1});
    [stone,roof,timber,dark].forEach(fogMaterial);
    const wall=new THREE.BoxGeometry(1,1,1);
    function add(group,geometry,material,x,y,z,sx=1,sy=1,sz=1){
      const m=new THREE.Mesh(geometry,material);m.position.set(x,y,z);m.scale.set(sx,sy,sz);group.add(m);return m;
    }
    function pitchedRoof(){
      const shape=new THREE.Shape();shape.moveTo(-0.52,0);shape.lineTo(0,0.45);shape.lineTo(0.52,0);shape.closePath();
      const g=new THREE.ExtrudeGeometry(shape,{depth:1.15,bevelEnabled:false});
      g.translate(0,0,-0.575);return g;
    }
    const gable=pitchedRoof(),tower=new THREE.CylinderGeometry(0.18,0.21,0.8,8);
    const cap=new THREE.ConeGeometry(0.25,0.32,8),trees=new THREE.ConeGeometry(0.11,1.15,7);
    const prototypes={};
    function house(g,x,z,s=1,angle=0){
      const h=new THREE.Group();h.position.set(x,0,z);h.rotation.y=angle;h.scale.setScalar(s);
      add(h,wall,stone,0,0.25,0,0.8,0.5,1);
      add(h,gable,roof,0,0.51,0,0.85,0.85,0.95);
      add(h,wall,dark,0,0.16,0.506,0.13,0.3,0.02);
      g.add(h);
    }
    for(const kind of ["capital","city","town","village","port","castle"]){
      const g=new THREE.Group();
      const fortified=["capital","city","castle"].includes(kind);
      const count=kind==="capital"?13:kind==="village"?3:7;
      for(let i=0;i<count;i++){
        const a=i*2.39996,r=0.45+Math.sqrt(i/count)*1.5;
        house(g,Math.cos(a)*r,Math.sin(a)*r,0.28+(i%3)*0.035,a);
      }
      if(fortified){
        for(let i=0;i<4;i++){
          const a=i*Math.PI/2,x=Math.cos(a)*2,z=Math.sin(a)*2;
          const w=add(g,wall,stone,x,0.24,z,0.13,0.48,4);w.rotation.y=-a;
          for(let j=-5;j<=5;j++){
            const t=add(g,wall,stone,x+Math.sin(a)*j*0.32,0.51,z+Math.cos(a)*j*0.32,0.17,0.12,0.17);
            t.rotation.y=a;
          }
        }
        for(const x of [-2,2])for(const z of [-2,2]){
          add(g,tower,stone,x,0.4,z);add(g,cap,roof,x,0.95,z);
        }
        add(g,wall,dark,0,0.22,2.07,0.35,0.42,0.025);
      }
      if(kind!=="village"){
        add(g,wall,stone,0,0.6,0,0.32,1.2,0.32);
        add(g,cap,roof,0,1.38,0,0.95,1.4,0.95);
        add(g,wall,dark,0,0.94,0.17,0.1,0.18,0.02);
      }
      if(kind==="port"){
        add(g,wall,timber,2,0.08,0,1.7,0.12,0.25);
        add(g,wall,timber,2.4,0.28,0.5,0.7,0.14,0.24);
        add(g,wall,timber,2.4,0.65,0.5,0.04,0.8,0.04);
      }
      for(let i=0;i<3;i++)add(g,trees,timber,-2.8+i*0.2,0.4,-1.5,0.6,0.7,0.6);
      prototypes[kind]=g;
    }
    const entries=cities.map(c=>{
      const g=(prototypes[c.t]||prototypes.town).clone(true),p=locate(c.lon,c.lat);
      g.position.set(p.x,0,p.z);g.rotation.y=(c.lon+c.lat)*0.3;scene.add(g);return {g,c};
    });
    // ---- 匿名小聚落：复用 village 原型，取 1/3 数量控制网格数 ----
    let hamletTotal=0;
    if(window.L1_HAMLETS&&window.L1_HAMLETS.places){
      const pts=window.L1_HAMLETS.places;
      for(let i=0;i<pts.length;i+=3){
        const g=prototypes.village.clone(true);
        entries.push({g,c:{lon:pts[i][0],lat:pts[i][1],t:"village",local:false,anonymous:true}});
        hamletTotal++;
      }
    }

    const frustum=new THREE.Frustum(),matrix=new THREE.Matrix4();
    let visible=0;
    return {
      update(distance,groundAt,enabled,camera,known=()=>true){
        frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
        visible=0;
        for(const {g,c} of entries){
          g.position.y=groundAt(g.position.x,g.position.z)+0.03;
          const limit=c.anonymous?45:(c.local?90:(c.t==="capital"?420:c.t==="village"?120:200));g.visible=enabled&&(window.__revealAll||known(g.position.x,g.position.z))&&distance<limit&&(c.anonymous||frustum.containsPoint(g.position));
          if(g.visible){g.scale.setScalar(Math.max(c.anonymous?1.2:0.13,Math.min(1.6,distance*0.012)));visible++;}
        }
      },
      state:()=>({total:entries.length,visible,variants:Object.keys(prototypes).length,hamlets:hamletTotal})
    };
  }
  return {create};
})();
