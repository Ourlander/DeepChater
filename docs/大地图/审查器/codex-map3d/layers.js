/* DSH datasets are read-only. All layers share the terrain's LCC transform. */
window.MapPoliticalLayers=(()=>{
  "use strict";
  const cartography=window.REVIEW_CARTOGRAPHY;
  const polities=cartography.polities;
  function makeAtlas(data,locate,world){
    const width=2048,height=1280,canvas=document.createElement("canvas");
    canvas.width=width;canvas.height=height;
    const ctx=canvas.getContext("2d",{willReadFrequently:true});
    const centers=[];
    polities.forEach((p,index)=>{
      ctx.beginPath();
      let largest=[],area=0;
      for(const ring of p.rings){
        const projected=ring.map(([lon,lat])=>locate(lon,lat));
        let a=0;
        projected.forEach((v,i)=>{
          const next=projected[(i+1)%projected.length];a+=v.x*next.z-next.x*v.z;
          const x=(v.x/data.worldWidth+0.5)*width,y=(v.z/data.worldHeight+0.5)*height;
          if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);
        });
        ctx.closePath();
        if(Math.abs(a)>area){area=Math.abs(a);largest=projected;}
      }
      ctx.fillStyle=`rgb(${index+1},0,0)`;ctx.fill("evenodd");
      if(largest.length)centers.push({polity:p,
        x:largest.reduce((s,v)=>s+v.x,0)/largest.length,
        z:largest.reduce((s,v)=>s+v.z,0)/largest.length});
    });
    const pixels=ctx.getImageData(0,0,width,height).data;
    function at(u,v){
      const x=Math.floor(u*width),y=Math.floor(v*height);
      if(x<0||y<0||x>=width||y>=height)return null;
      return polities[pixels[(y*width+x)*4]-1]||null;
    }
    // Choose an interior point if a concave outline's average lies outside it.
    for(const c of centers){
      if(at(c.x/data.worldWidth+0.5,c.z/data.worldHeight+0.5)?.id===c.polity.id)continue;
      let best=Infinity;
      for(let y=0;y<height;y+=4)for(let x=0;x<width;x+=4){
        if(pixels[(y*width+x)*4]!==polities.indexOf(c.polity)+1)continue;
        const wx=(x/width-0.5)*data.worldWidth,wz=(y/height-0.5)*data.worldHeight;
        const d=(wx-c.x)**2+(wz-c.z)**2;
        if(d<best){best=d;c.fallback={x:wx,z:wz};}
      }
      if(c.fallback)Object.assign(c,c.fallback);
    }
    const surfaces=[];
    function surface(rect,w,h,labelsOnly=false){
      const canvas=document.createElement("canvas");canvas.width=w;canvas.height=h;
      const c=canvas.getContext("2d");
      let texture;
      function path(rings){
        c.beginPath();
        for(const ring of rings){ring.forEach(([lon,lat],i)=>{
          const p=locate(lon,lat),u=p.x/data.worldWidth+0.5,v=p.z/data.worldHeight+0.5;
          const x=(u-rect[0])/(rect[2]-rect[0])*w,y=(v-rect[1])/(rect[3]-rect[1])*h;
          if(i)c.lineTo(x,y);else c.moveTo(x,y);
        });c.closePath();}
      }
      function mapPoint(lon,lat){
        const p=locate(lon,lat);
        return {x:(p.x/data.worldWidth+0.5-rect[0])/(rect[2]-rect[0])*w,
          y:(p.z/data.worldHeight+0.5-rect[1])/(rect[3]-rect[1])*h};
      }
      function territoryText(p,text,province){
        const rings=p.rings;
        let best=null,bestArea=0;
        for(const ring of rings){
          const pts=ring.map(v=>mapPoint(...v));let area=0;
          pts.forEach((a,i)=>{const b=pts[(i+1)%pts.length];area+=a.x*b.y-b.x*a.y;});
          if(Math.abs(area)>bestArea){bestArea=Math.abs(area);best=pts;}
        }
        if(!best||bestArea<50)return;
        const minX=Math.min(...best.map(p=>p.x)),maxX=Math.max(...best.map(p=>p.x));
        const minY=Math.min(...best.map(p=>p.y)),maxY=Math.max(...best.map(p=>p.y));
        const anchor=p.label?mapPoint(...p.label):{x:(minX+maxX)/2,y:(minY+maxY)/2};
        const width=maxX-minX,height=maxY-minY;
        if(maxX<0||minX>w||maxY<0||minY>h)return;
        const angle=height>width*1.5?-Math.PI/3:width>height*1.8?-0.12:0;
        const span=Math.max(width,height*0.72);
        const font=Math.min(province?28:60,Math.max(province?7:8,span/Math.max(3,text.length)*0.52),height*0.42);
        c.save();path(rings);c.clip("evenodd");
        c.translate(anchor.x,anchor.y);c.rotate(angle);
        c.font=`600 ${font}px Georgia,"Microsoft YaHei",serif`;
        c.textAlign="center";c.textBaseline="middle";
        c.strokeStyle="rgba(25,37,31,0.7)";c.lineWidth=font*0.065;
        c.fillStyle=province?"rgba(255,242,203,0.8)":"rgba(247,237,209,0.85)";
        c.strokeText(text,0,0,span*0.88);c.fillText(text,0,0,span*0.88);c.restore();
      }
      function paint(){
        c.globalCompositeOperation="source-over";c.clearRect(0,0,w,h);
        if(!labelsOnly){
          path(cartography.land);c.fillStyle="#82917a";c.fill("evenodd");
          for(const p of polities){path(p.rings);c.fillStyle=`rgb(${p.color.join(",")})`;c.fill("evenodd");}
          for(const p of cartography.provinces){
            const owner=polities.find(v=>v.id===world.owner(p));path(p.rings);
            c.fillStyle=`rgb(${owner.color.join(",")})`;c.fill("evenodd");
            if(world.get().owners[p.id]){
              c.strokeStyle="rgba(30,43,32,0.9)";c.lineWidth=rect[0]===0?0.6:2;
              c.stroke();
            }
          }
          c.globalCompositeOperation="destination-in";path(cartography.land);c.fillStyle="#fff";c.fill("evenodd");
        }else{
          if(rect[0]===0){
            for(const p of polities)territoryText(p,world.name(p),false);
            // Remove obsolete lettering from transferred districts, then label the new owner.
            for(const p of cartography.provinces)if(world.get().owners[p.id]){
              c.save();c.globalCompositeOperation="destination-out";path(p.rings);c.fill("evenodd");c.restore();
              territoryText(p,world.name(polities.find(v=>v.id===world.owner(p))),false);
            }
          }else for(const p of cartography.provinces)territoryText(p,p.n,true);
        }
        if(texture)texture.needsUpdate=true;
      }
      paint();
      texture=new THREE.CanvasTexture(canvas);
      texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;
      surfaces.push(paint);
      return texture;
    }
    const regionPoints=[[9.3,41.8],[13.2,45.0],[9.3,45.0],[13.2,41.8]].map(a=>locate(...a));
    const region=[
      Math.min(...regionPoints.map(p=>p.x))/data.worldWidth+0.5,
      Math.min(...regionPoints.map(p=>p.z))/data.worldHeight+0.5,
      Math.max(...regionPoints.map(p=>p.x))/data.worldWidth+0.5,
      Math.max(...regionPoints.map(p=>p.z))/data.worldHeight+0.5];
    return {at,centers,texture:surface([0,0,1,1],width,height),
      localTexture:surface(region,1024,1024),region,
      countryNames:surface([0,0,1,1],width,height,true),
      provinceNames:surface(region,1024,1024,true),refresh:()=>surfaces.forEach(paint=>paint())};
  }
  function create(api){
    const {scene,camera,data,locate,groundAt,politicalAtlas,getDistance,world}=api;
    const root=document.getElementById("labels"),selection=document.getElementById("selection");
    const settings={political:true,borders:true,provinces:true,cities:true};
    let selected=null,lastDistance=-1,visibleLabels=0;
    const labels=[],lines=[],markers=new THREE.Group();scene.add(markers);
    const byPolity=new Map(polities.map(p=>[p.id,p]));
    const provinces=window.L1_PROVINCES.provinces;
    const localNames=new Map(window.L2_VECTORS.provinces.map(p=>[p.id,p.n]));
    const globalCities=cartography.cities.filter(c=>!c.local);
    const localCities=cartography.cities.filter(c=>c.local);
    // Local records replace near-identical Europe records without duplicate city labels.
    const cities=globalCities.filter(c=>!localCities.some(l=>c.n===l.n&&
      Math.hypot(c.lon-l.lon,c.lat-l.lat)<0.15)).concat(localCities);
    function label(text,x,z,kind,extra={}){
      const el=document.createElement(kind==="city"?"button":"span");
      el.className="map-label "+kind;el.textContent=text;el.hidden=true;
      root.appendChild(el);const item={el,x,z,kind,...extra};labels.push(item);return item;
    }
    // Country and province names are painted across their territory on the terrain.
    for(const c of cities){
      const p=locate(c.lon,c.lat);
      const symbol=c.t==="capital"?"♜":c.t==="port"?"⚓":c.t==="village"?"·":"◆";
      const tier=(window.CITY_TIERS&&window.CITY_TIERS[c.id]!=null)?window.CITY_TIERS[c.id]:3;
      const item=label(symbol+" "+c.n,p.x,p.z,"city",{city:c,priority:c.t==="capital"?1:tier+1,tier});
      item.el.title=c.n;item.el.dataset.cityId=c.id;
      item.el.addEventListener("click",()=>selectCity(c.id));
    }
    // 到最近城市的距离（度）：用来判断这块地有没有"内容"
    function nearestCityDeg(lon,lat){
      let best=99;
      for(const c of cities){
        const d=Math.hypot((c.lon-lon)*0.73,c.lat-lat);
        if(d<best)best=d;
      }
      return best;
    }
    function ownerAt(p){return politicalAtlas.at(p.x/data.worldWidth+0.5,p.z/data.worldHeight+0.5);}
    function addLines(segments,color,opacity,kind,clip){
      const coords=[];
      for(const segment of segments){
        for(let i=1;i<segment.length;i++){
          const a=locate(...segment[i-1]),b=locate(...segment[i]);
          // Small samples permit land/owner clipping and terrain-conforming borders.
          const count=Math.min(300,Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.z-a.z)/1.5)));
          for(let j=0;j<count;j++){
            const u=j/count,v=(j+1)/count;
            const x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u;
            const xx=a.x+(b.x-a.x)*v,zz=a.z+(b.z-a.z)*v;
            if(Math.abs(x)>data.worldWidth/2||Math.abs(z)>data.worldHeight/2||
              Math.abs(xx)>data.worldWidth/2||Math.abs(zz)>data.worldHeight/2)continue;
            if(groundAt(x,z)<=0||groundAt(xx,zz)<=0)continue;
            if(clip&&(!clip({x,z})||!clip({x:xx,z:zz})))continue;
            coords.push(x,groundAt(x,z),z,xx,groundAt(xx,zz),zz);
          }
        }
      }
      const geo=new THREE.BufferGeometry();geo.setAttribute("position",new THREE.Float32BufferAttribute(coords,3));
      const line=new THREE.LineSegments(geo,new THREE.LineBasicMaterial({
        color,transparent:true,opacity,depthTest:true,depthWrite:false}));
      line.renderOrder=4;line.userData={kind,base:new Float32Array(coords)};
      api.fogMaterial(line.material);
      scene.add(line);lines.push(line);
    }
    addLines(polities.flatMap(p=>p.rings.map(r=>r.concat([r[0]]))),0x27342b,0.95,"borders",null);
    const provinceSegments=[];
    for(const p of provinces){
      const cell=p.cell;
      if(!cell?.length)continue;
      if(nearestCityDeg(
        cell.reduce((s,v)=>s+v[0],0)/cell.length,
        cell.reduce((s,v)=>s+v[1],0)/cell.length)>0.55)continue;   // >约 60 km 无城市 → 不画
      for(let i=0;i<cell.length;i++){
        const a=cell[i],b=cell[(i+1)%cell.length];
        const midpoint=locate((a[0]+b[0])/2,(a[1]+b[1])/2);
        if(ownerAt(midpoint)?.id===p.pol)provinceSegments.push([a,b]);
      }
    }
    addLines(provinceSegments,0x6f8296,0.42,"provinces",p=>Boolean(ownerAt(p)));
    addLines(cartography.provinces.flatMap(p=>p.rings),0x9fb4c9,0.6,"local",p=>Boolean(ownerAt(p)));
    addLines(cartography.roads.map(r=>r.pts),0x7a4a22,0.9,"roads",p=>Boolean(ownerAt(p)));
    addLines(cartography.rivers,0x376c7c,0.8,"rivers",null);
    // ---- 全欧细节：行政区划 / 道路 / 河流 / 湖泊（DSH 数据）----
    if(window.L1_PROVINCES_LOD2){
      const p2=[];
      for(const pv of window.L1_PROVINCES_LOD2.provinces){
        const cell=pv.cell;
        if(!cell||cell.length<3)continue;
        const cx=cell.reduce((s,v)=>s+v[0],0)/cell.length;
        const cy=cell.reduce((s,v)=>s+v[1],0)/cell.length;
        if(nearestCityDeg(cx,cy)>0.36)continue;                     // >约 40 km 无城市 → 不画
        for(let i=0;i<cell.length;i++){
          const a=cell[i],b=cell[(i+1)%cell.length];
          p2.push([a,b]);
        }
      }
      addLines(p2,0x7d90a4,0.38,"provinces2",null);
    }
    if(window.L1_WATER){
      addLines(window.L1_WATER.rivers.map(r=>r.pts),0x7cc3da,0.9,"eorivers",null);
    }
    if(window.L1_LAKES10){
      addLines(window.L1_LAKES10.lakes.flatMap(l=>l.rings.map(r=>r.concat([r[0]]))),
        0x7cc3da,0.95,"eolakes",null);
    }
    const RD = window.L1_ROADS_NATURAL || window.L1_ROADS;
    if(RD){
      const main=[],sec=[];
      for(const road of RD.roads){
        (road.cls==="sec"?sec:main).push(road.pts);
      }
      addLines(main,0x7a4a22,0.95,"eoroads",null);
      addLines(sec,0x8a5c33,0.75,"eoroads_sec",null);
      if(RD.tracks) addLines(RD.tracks.map(t=>t.pts),0x9c7a52,0.7,"tracks",null);
    }
    function selectCity(id){
      const c=cities.find(c=>c.id===id);if(!c)return false;
      const position=locate(c.lon,c.lat);
      if(api.fogEnabled()&&!world.known(position.x,position.z))return false;
      selected=id;
      const p=locate(c.lon,c.lat);
      const localName=window.L2_VECTORS.polity_names[c.pol];
      const territory=cartography.provinces.find(v=>v.id===c.pv);
      const owner=byPolity.get(territory?world.owner(territory):c.pol)||(localName?{name:localName,approx:true}:ownerAt(p));
      const province=localNames.get(c.pv)||provinces.find(v=>v.id===c.id)?.n;
      selection.replaceChildren();selection.hidden=false;
      const close=document.createElement("button");close.textContent="×";close.title="关闭";
      close.onclick=()=>{selection.hidden=true;selected=null;};selection.appendChild(close);
      const heading=document.createElement("h2");heading.textContent=c.n;selection.appendChild(heading);
      const type={capital:"首府",port:"港口",city:"城市",town:"城镇",village:"村落",castle:"城堡"};
      for(const text of [
        "地点："+(type[c.t]||"聚落"),
        "国家："+(owner?world.name(owner):c.pol||"未标注"),
        "行省／领地："+(province||"本地区划待考证"),
        "归属口径：地图区域，非封建产权",
        "1450 参考 · 艺术化近似疆界"
      ]){const el=document.createElement("p");el.textContent=text;selection.appendChild(el);}
      const status=document.createElement("p");status.id="travel-result";selection.appendChild(status);
      const travel=document.createElement("button");travel.textContent="前往";travel.className="command";
      travel.onclick=()=>{const result=world.route(c.id);status.textContent=result.ok?"队伍已出发":result.reason;};
      selection.appendChild(travel);
      return true;
    }
    for(const key of Object.keys(settings)){
      document.getElementById(key).addEventListener("change",e=>{
        settings[key]=e.target.checked;
        if(key==="political")api.setPolitical(settings[key]);
        update();
      });
    }
    const settlements=MapSettlementModels.create(cities,locate,scene,api.fogMaterial,groundAt);
    window.__stl=settlements;
    const vector=new THREE.Vector3(),occupied=[];
    // tier 决定"多远还能看见"：tier1 重要城市 2000、tier2 1100、tier3 650
    function tierDistance(city){
      const t=(window.CITY_TIERS&&window.CITY_TIERS[city.id]!=null)?window.CITY_TIERS[city.id]:3;
      return t===0?Infinity:t===1?2000:t===2?1100:650;
    }
    function update(){
      const distance=getDistance();
      settlements.update(distance,groundAt,settings.cities,camera,
        (x,z)=>!api.fogEnabled()||Boolean(world.known(x,z)));
      if(lastDistance!==distance){
        for(const line of lines){
          const a=line.geometry.attributes.position,base=line.userData.base;
          for(let i=0;i<a.count;i++)a.setY(i,groundAt(base[i*3],base[i*3+2])+Math.max(0.04,distance*0.0009));
          a.needsUpdate=true;
        }
        lastDistance=distance;
      }
      for(const line of lines){
        const kind=line.userData.kind;
        if(kind==="provinces"||kind==="provinces2"){
          line.material.opacity=THREE.MathUtils.lerp(0.14,0.45,
            1-THREE.MathUtils.smoothstep(distance,60,320));
        }
        line.visible=kind==="borders"?settings.borders:
          kind==="provinces"?settings.provinces&&distance<900&&distance>80:
          kind==="provinces2"?settings.provinces&&distance<200:
          kind==="local"?settings.provinces&&distance<100:
          kind==="rivers"?distance<650:
          kind==="eorivers"?distance<1700:
          kind==="eolakes"?distance<1600:
          kind==="eoroads"?distance<1500:
          kind==="eoroads_sec"?distance<900:
          kind==="tracks"?distance<45:
          distance<65;
      }
      occupied.length=0;visibleLabels=0;
      // UI rectangles are also occupied so labels cannot cover controls or selection.
      for(const el of [document.getElementById("toolbar"),document.getElementById("hud"),document.getElementById("campaign"),selection]){
        if(el.hidden)continue;
        const r=el.getBoundingClientRect();occupied.push({l:r.left,r:r.right,t:r.top,b:r.bottom});
      }
      for(const item of labels.slice().sort((a,b)=>a.priority-b.priority)){
        const {el,kind,city}=item;
        let show=kind==="country"?distance>100:
          kind==="province"?settings.provinces&&distance<100&&distance>12:
          settings.cities&&(!city.local||distance<120)&&(city.t==="capital"||distance<650||distance<tierDistance(city));
        if(api.fogEnabled()&&!world.known(item.x,item.z))show=false;
        el.hidden=true;if(!show)continue;
        vector.set(item.x,groundAt(item.x,item.z)+Math.max(0.15,distance*0.001),item.z).project(camera);
        if(vector.z<-1||vector.z>1)continue;
        const x=(vector.x+1)*innerWidth/2,y=(1-vector.y)*innerHeight/2-(kind==="city"&&distance<90?24:0);
        el.style.left=x+"px";el.style.top=y+"px";el.hidden=false;
        const w=el.offsetWidth,h=el.offsetHeight;
        const rect={l:x-w/2-5,r:x+w/2+5,t:y-h/2-4,b:y+h/2+4};
        if(rect.l<4||rect.r>innerWidth-4||rect.t<4||rect.b>innerHeight-4||
          occupied.some(o=>rect.l<o.r&&rect.r>o.l&&rect.t<o.b&&rect.b>o.t)){
          el.hidden=true;continue;
        }
        occupied.push(rect);visibleLabels++;
      }
    }
    return {update,selectCity,refresh:()=>{
      if(selected){const id=selected;if(!selectCity(id)){selected=null;selection.hidden=true;}}
      update();
    },state:()=>({
      settings:{...settings},countries:polities.length,provinces:provinces.length,cities:cities.length,
      localProvinces:localNames.size,visibleLabels,selected,models:settlements.state(),
      visibleBorders:lines.filter(l=>l.visible).map(l=>l.userData.kind)
    })};
  }
  return {makeAtlas,create};
})();
