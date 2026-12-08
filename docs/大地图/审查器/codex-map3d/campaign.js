window.MapCampaign=(()=>{
  function create({world,scene,groundAt,getDistance}){
    const image=new Uint8Array(1024*640*4);
    const texture=new THREE.DataTexture(image,1024,640,THREE.RGBAFormat);
    texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;
    const uniforms={knowledgeMap:{value:texture},observer:{value:new THREE.Vector3()},
      knowledgeEnabled:{value:1},visionRadius:{value:world.vision}};
    let fog=true,revision=-1,politicalRevision=world.politicalRevision(),walkingPhase=0,last=performance.now(),elapsed=0;
    function fogMaterial(material){
      const before=material.onBeforeCompile;
      material.onBeforeCompile=shader=>{
        if(before)before(shader);
        Object.assign(shader.uniforms,uniforms);
        shader.vertexShader="varying vec3 knowledgeWorld;\n"+shader.vertexShader;
        shader.vertexShader=shader.vertexShader.replace("#include <project_vertex>",
          "#include <project_vertex>\nknowledgeWorld=(modelMatrix*vec4(transformed,1.0)).xyz;");
        shader.fragmentShader="varying vec3 knowledgeWorld;\nuniform sampler2D knowledgeMap;\nuniform vec3 observer;"+
          "\nuniform float knowledgeEnabled;\nuniform float visionRadius;\n"+shader.fragmentShader;
        shader.fragmentShader=shader.fragmentShader.replace("#include <dithering_fragment>",
          "#include <dithering_fragment>\nvec2 ku=vec2(knowledgeWorld.x/1400.0+0.5,knowledgeWorld.z/875.0+0.5);"+
          "\nfloat k=texture2D(knowledgeMap,ku).r;"+
          "\nfloat sight=1.0-smoothstep(visionRadius*0.80,visionRadius,distance(knowledgeWorld.xz,observer.xz));"+
          "\nvec3 unknown=vec3(0.10,0.15,0.16);"+
          "\nvec3 memory=mix(vec3(dot(gl_FragColor.rgb,vec3(0.3,0.59,0.11))),gl_FragColor.rgb,0.30)*0.64;"+
          "\nvec3 chart=mix(unknown,memory,smoothstep(0.05,0.48,k));"+
          "\nvec3 explored=mix(chart,memory,smoothstep(0.55,0.9,k));"+
          "\ngl_FragColor.rgb=mix(gl_FragColor.rgb,mix(explored,gl_FragColor.rgb,sight),knowledgeEnabled);");
      };
      material.needsUpdate=true;
    }
    function soldier(color){
      const group=new THREE.Group(),cloth=new THREE.MeshStandardMaterial({color,roughness:1});
      const steel=new THREE.MeshStandardMaterial({color:0xa9aaa0,roughness:0.7});
      const wood=new THREE.MeshStandardMaterial({color:0x5c4b34,roughness:1});
      const skin=new THREE.MeshStandardMaterial({color:0xb99774,roughness:1});
      function mesh(g,m,x,y,z){const o=new THREE.Mesh(g,m);o.position.set(x,y,z);group.add(o);return o;}
      mesh(new THREE.CylinderGeometry(0.18,0.28,0.55,8),cloth,0,0.75,0);
      mesh(new THREE.SphereGeometry(0.14,10,8),skin,0,1.15,0);
      mesh(new THREE.SphereGeometry(0.17,10,6,0,Math.PI*2,0,Math.PI/2),steel,0,1.19,0);
      const legs=[-1,1].map(s=>mesh(new THREE.CylinderGeometry(0.065,0.08,0.45,7),wood,s*0.11,0.28,0));
      const arms=[-1,1].map(s=>mesh(new THREE.CylinderGeometry(0.055,0.075,0.44,7),cloth,s*0.27,0.78,0));
      mesh(new THREE.CylinderGeometry(0.018,0.018,1.7,6),wood,0.36,1.1,0);
      mesh(new THREE.ConeGeometry(0.07,0.22,5),steel,0.36,2.03,0);
      mesh(new THREE.BoxGeometry(0.44,0.30,0.025),cloth,0.57,1.75,0);
      mesh(new THREE.CylinderGeometry(0.35,0.35,0.035,20),steel,0,0.02,0);
      scene.add(group);return {group,legs,arms};
    }
    const player=soldier(0x9e3935),enemy=soldier(0x446b8a);
    const routeMaterial=new THREE.LineBasicMaterial({color:0xe3c575,depthTest:false});
    fogMaterial(routeMaterial);
    const routeLine=new THREE.Line(new THREE.BufferGeometry(),routeMaterial);scene.add(routeLine);
    function update(){
      const now=performance.now(),dt=Math.min(0.25,(now-last)/1000);last=now;elapsed+=dt;
      const state=world.get();
      if(politicalRevision!==world.politicalRevision()){
        politicalRevision=world.politicalRevision();refresh();
      }
      if(!state.paused&&elapsed>0.15){world.advance(elapsed*0.7);elapsed=0;}
      uniforms.observer.value.set(state.player.x,0,state.player.z);
      if(revision!==state.revision){
        for(let i=0;i<world.knowledge.length;i++){
          const v=world.knowledge[i]*127;image[i*4]=v;image[i*4+1]=v;image[i*4+2]=v;image[i*4+3]=255;
        }
        texture.needsUpdate=true;revision=state.revision;
        const points=[state.player,...state.player.route].map(p=>new THREE.Vector3(p.x,groundAt(p.x,p.z)+0.1,p.z));
        const old=routeLine.geometry;routeLine.geometry=new THREE.BufferGeometry().setFromPoints(points);old.dispose();
      }
      const scale=Math.max(0.3,Math.min(12,getDistance()*0.035));
      player.group.position.set(state.player.x,groundAt(state.player.x,state.player.z)+0.12,state.player.z);
      player.group.scale.setScalar(scale);
      player.group.visible=getDistance()<700;
      if(state.player.route.length){
        const target=state.player.route[0];
        player.group.rotation.y=Math.atan2(target.x-state.player.x,target.z-state.player.z);
      }
      if(!state.paused&&state.player.route.length)walkingPhase+=dt*8;
      player.legs.forEach((leg,i)=>leg.rotation.x=state.paused?0:Math.sin(walkingPhase+i*Math.PI)*0.45);
      player.arms.forEach((arm,i)=>arm.rotation.x=state.paused?0:-Math.sin(walkingPhase+i*Math.PI)*0.35);
      enemy.group.position.set(state.enemy.x,groundAt(state.enemy.x,state.enemy.z)+0.12,state.enemy.z);
      enemy.group.scale.setScalar(scale);
      enemy.group.visible=(!fog||world.visible(state.enemy.x,state.enemy.z))&&getDistance()<700;
      routeLine.visible=state.player.route.length>0;
      document.getElementById("campaign-clock").textContent=
        "第 "+(Math.floor(state.hours/24)+1)+" 天 "+(Math.floor(state.hours)%24)+":00 · "+(state.paused?"暂停":"行军");
    }
    document.getElementById("fog").onchange=e=>{fog=e.target.checked;uniforms.knowledgeEnabled.value=Number(fog);};
    document.getElementById("learn-map").onclick=()=>{
      const result=world.learn("tuscany-chart");document.getElementById("campaign-result").textContent=result.ok?"已阅读托斯卡纳地图抄本":result.reason;
    };
    document.getElementById("pause").onclick=()=>world.pause();
    document.getElementById("save-world").onclick=()=>{
      try{localStorage.setItem("newera-map-v1",world.save());document.getElementById("campaign-result").textContent="已保存";}
      catch{document.getElementById("campaign-result").textContent="保存失败";}
    };
    let refresh=()=>{};
    document.getElementById("load-world").onclick=()=>{
      let ok=false;try{ok=world.load(localStorage.getItem("newera-map-v1"));}catch{}
      document.getElementById("campaign-result").textContent=ok?"已读取":"无有效存档";
    };
    document.getElementById("scenario").onclick=()=>{
      const changed=world.event({id:"scenario-transfer-"+world.get().events.length,type:"transfer",province:"prov_firenze",owner:"pol_siena"});
      document.getElementById("campaign-result").textContent=changed?"演练：佛罗伦萨地区控制权变化（非历史事件）":"事件未生效";
    };
    return {update,fogMaterial,enabled:()=>fog,uniforms,onRefresh:fn=>refresh=fn,
      state:()=>({fog,enemyVisible:enemy.group.visible,unitPosition:player.group.position.toArray(),...world.stats()})};
  }
  return {create};
})();
