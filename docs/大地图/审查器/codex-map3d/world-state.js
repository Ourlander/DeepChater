/* Engine-independent prototype state. No wall clock or renderer dependencies. */
(function(root){
  "use strict";
  function create(data,locate){
    const cities=new Map(data.cities.map(c=>[c.id,{...c,...locate(c.lon,c.lat)}]));
    const polities=new Set(data.polities.map(p=>p.id)),provinces=new Set(data.provinces.map(p=>p.id));
    const nodes=[],edges=[],keys=new Map();
    function node(p){
      const key=p.x.toFixed(4)+","+p.z.toFixed(4);
      if(keys.has(key))return keys.get(key);
      const id=nodes.length;keys.set(key,id);nodes.push(p);edges.push([]);return id;
    }
    function link(a,b){
      const cost=Math.hypot(nodes[a].x-nodes[b].x,nodes[a].z-nodes[b].z);
      edges[a].push({to:b,cost});edges[b].push({to:a,cost});
    }
    for(const road of data.roads){
      let last=null;
      for(const p of road.pts){
        const id=node(locate(...p));if(last!==null&&id!==last)link(last,id);last=id;
      }
    }
    for(const c of cities.values()){
      let best=-1,d=Infinity;
      nodes.forEach((p,i)=>{const v=Math.hypot(p.x-c.x,p.z-c.z);if(v<d){d=v;best=i;}});
      if(best>=0&&d<1.2){c.node=node({x:c.x,z:c.z});if(c.node!==best)link(c.node,best);}
    }
    const start=cities.get("loc_fi_florence"),enemy=cities.get("loc_si_siena");
    const knowledge=new Uint8Array(1024*640);
    let politicalRevision=0;
    let state={version:1,hours:0,revision:0,owners:{},names:{},events:[],sources:[],
      player:{x:start.x,z:start.z,cityId:start.id,route:[],target:null},
      enemy:{x:enemy.x,z:enemy.z},paused:true};
    function index(x,z){
      const col=Math.floor((x/1400+0.5)*1024),row=Math.floor((z/875+0.5)*640);
      return col>=0&&col<1024&&row>=0&&row<640?row*1024+col:-1;
    }
    function reveal(x,z,radius,level){
      const cx=(x/1400+0.5)*1024,cy=(z/875+0.5)*640,r=radius/1400*1024;
      let changed=false;
      for(let y=Math.max(0,Math.floor(cy-r));y<=Math.min(639,Math.ceil(cy+r));y++)
        for(let x=Math.max(0,Math.floor(cx-r));x<=Math.min(1023,Math.ceil(cx+r));x++){
          if((x-cx)**2+(y-cy)**2>r*r)continue;
          const i=y*1024+x;if(knowledge[i]<level){knowledge[i]=level;changed=true;}
        }
      if(changed)state.revision++;
    }
    const vision=2.8;
    reveal(start.x,start.z,vision,2);
    function known(x,z){const i=index(x,z);return i<0?0:knowledge[i];}
    function visible(x,z){return Math.hypot(x-state.player.x,z-state.player.z)<=vision;}
    function route(cityId){
      const target=cities.get(cityId);
      if(!target||target.node===undefined)return {ok:false,reason:"此地点尚无可通行道路"};
      if(!known(target.x,target.z))return {ok:false,reason:"尚不知道此地点的位置"};
      let first=-1,d=Infinity;
      nodes.forEach((p,i)=>{const v=Math.hypot(p.x-state.player.x,p.z-state.player.z);if(v<d){d=v;first=i;}});
      const costs=new Float64Array(nodes.length).fill(Infinity),previous=new Int32Array(nodes.length).fill(-1);
      const visited=new Set();costs[first]=0;
      while(visited.size<nodes.length){
        let current=-1,best=Infinity;
        costs.forEach((v,i)=>{if(!visited.has(i)&&v<best){best=v;current=i;}});
        if(current<0)break;if(current===target.node)break;
        visited.add(current);
        for(const e of edges[current])if(best+e.cost<costs[e.to]){
          costs[e.to]=best+e.cost;previous[e.to]=current;
        }
      }
      if(!Number.isFinite(costs[target.node]))return {ok:false,reason:"道路尚未连通"};
      const path=[];let n=target.node;
      while(n!==-1){path.unshift({...nodes[n]});n=previous[n];}
      state.player.route=path;state.player.target=cityId;state.paused=false;state.revision++;
      return {ok:true,distance:costs[target.node]};
    }
    function advance(hours){
      if(!Number.isFinite(hours)||hours<0||hours>10000)throw Error("Invalid hours");
      state.hours+=hours;
      let left=hours*0.65; // ~3.5km/hour in this LCC world scale.
      const player=state.player;
      while(left>0&&player.route.length){
        const to=player.route[0],dx=to.x-player.x,dz=to.z-player.z,d=Math.hypot(dx,dz);
        if(d<1e-9){player.route.shift();continue;}
        const step=Math.min(left,d,vision*0.4);
        player.x+=dx/d*step;player.z+=dz/d*step;left-=step;
        reveal(player.x,player.z,vision,2);
        if(step>=d-1e-9)player.route.shift();
      }
      if(!player.route.length&&player.target){player.cityId=player.target;player.target=null;state.paused=true;}
      state.revision++;
    }
    function learn(source){
      if(source!=="tuscany-chart")return {ok:false,reason:"未知资料"};
      if(state.sources.includes(source))return {ok:false,reason:"已经阅读"};
      // Knowledge of a place never grants current enemy visibility or direct exploration.
      for(const c of cities.values())if(c.local)reveal(c.x,c.z,5,1);
      state.sources.push(source);state.revision++;return {ok:true};
    }
    function event(e){
      if(!e||typeof e.id!=="string"||!e.id||e.id.length>120)return false;
      if(state.events.some(v=>v.id===e.id))return false;
      if(e.type==="transfer"&&provinces.has(e.province)&&polities.has(e.owner)){
        state.owners[e.province]=e.owner;
      }else if(e.type==="rename"&&polities.has(e.polity)&&typeof e.name==="string"&&e.name.trim().length<=40&&e.name.trim()){
        state.names[e.polity]=e.name.trim();
      }else return false;
      state.events.push({...e,hour:state.hours});state.revision++;politicalRevision++;return true;
    }
    function save(){return JSON.stringify({...state,knowledge:Array.from(knowledge)});}
    function load(text){
      try{
        const s=JSON.parse(text);
        if(s.version!==1||!Number.isFinite(s.hours)||s.hours<0||!Number.isSafeInteger(s.revision)||
          !Array.isArray(s.knowledge)||s.knowledge.length!==knowledge.length||
          !s.knowledge.every(n=>Number.isInteger(n)&&n>=0&&n<=2)||!s.player||
          ![s.player.x,s.player.z,s.enemy?.x,s.enemy?.z].every(Number.isFinite)||
          Math.abs(s.player.x)>700||Math.abs(s.player.z)>437.5||
          Math.abs(s.enemy.x)>700||Math.abs(s.enemy.z)>437.5||
          !Array.isArray(s.player.route)||s.player.route.length>nodes.length+1||
          !s.player.route.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.z)&&Math.abs(p.x)<=700&&Math.abs(p.z)<=437.5)||
          (s.player.target!==null&&!cities.has(s.player.target))||!cities.has(s.player.cityId)||
          !s.owners||!s.names||typeof s.paused!=="boolean"||
          !Object.entries(s.owners).every(([id,p])=>provinces.has(id)&&polities.has(p))||
          !Object.entries(s.names).every(([id,n])=>polities.has(id)&&typeof n==="string"&&n.length>0&&n.length<=40)||
          !Array.isArray(s.sources)||!s.sources.every(n=>n==="tuscany-chart")||
          !Array.isArray(s.events)||s.events.length>10000||
          !s.events.every(e=>typeof e.id==="string"&&Number.isFinite(e.hour)))return false;
        const restored={version:1,hours:s.hours,revision:state.revision+1,owners:{...s.owners},names:{...s.names},
          events:s.events,sources:s.sources,player:s.player,enemy:s.enemy,paused:s.paused};
        knowledge.set(s.knowledge);state=restored;politicalRevision++;return true;
      }catch{return false;}
    }
    return {cities,knowledge,vision,known,visible,route,advance,learn,event,save,load,
      get:()=>state,politicalRevision:()=>politicalRevision,owner:p=>state.owners[p.id]||p.pol,
      name:p=>state.names[p.id]||p.name,pause:()=>{state.paused=!state.paused;},
      stats:()=>({hours:state.hours,revision:state.revision,explored:knowledge.filter(v=>v===2).length,
        learned:knowledge.filter(v=>v===1).length,events:state.events.length,paused:state.paused,
        player:{...state.player},enemyVisible:visible(state.enemy.x,state.enemy.z)})};
  }
  const api={create};
  if(typeof module!=="undefined")module.exports=api;else root.MapWorldState=api;
})(typeof window!=="undefined"?window:globalThis);
