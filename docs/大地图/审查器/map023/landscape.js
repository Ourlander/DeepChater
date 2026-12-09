/* MAP-019: symbolic crop mosaic; MAP-016: static hydrography and clustered vegetation, joined path ribbons and approximate level lake meshes. No gameplay ownership. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.LandscapeLayer=api})(globalThis,function(){
'use strict';const Art=typeof module==='object'&&module.exports?require('./art_profile.js'):globalThis.MapArt;
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function hash(x,z,s=0){let h=Math.imul(x|0,374761393)^Math.imul(z|0,668265263)^Math.imul(s+1450,1274126177);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967296;}
function coverAt(m,meta,buf,x,z){if(x<0||z<0||x>=m.widthKm||z>=m.depthKm)return [0,0,0];const i=(Math.floor(z/m.depthKm*meta.height)*meta.width+Math.floor(x/m.widthKm*meta.width))*3;return [buf[i]/255,buf[i+1]/255,buf[i+2]/255];}
// Artistic forest clearings and groves, shared with terrain shading.
function smoothRange(a,b,x){const v=clamp((x-a)/(b-a),0,1);return v*v*(3-2*v);}
function groveAt(x,z){return smoothRange(.28,.70,.50+.22*Math.sin(x*1.37+z*.38)*Math.sin(z*1.19-x*.31)+.17*Math.sin(x*.47-z*.83)+.10*Math.cos(x*2.93+z*2.41));}
function farmPriority(forest,farm){return smoothRange(.06,.30,farm-.65*forest);}
function landscapeMix(forest,farm,x,z){const wood=clamp(forest*1.30,0,1)*(.12+.88*groveAt(x,z));return [wood,clamp(farm*1.18*(1-.86*wood),0,1)];}
function cameraPlan(cx,cz,span,aspect){const step=span<=70?.15:span<=160?.34:1.0,cell=span<=70?2:span<=160?5:10;return {cx:Math.round(cx/cell)*cell,cz:Math.round(cz/cell)*cell,r:Math.ceil((span*.78*Math.max(1,aspect)+cell)/cell)*cell,step,span,treeLimit:12000,treeTriangleLimit:420000,segmentLimit:18000};}
// Interior triangles match TerrainLOD.geometry. Transitional strip cells use exact indexed triangles.
function groundSampler(T,terrain){const entries=terrain.map(mesh=>{const a=mesh.geometry.attributes.position.array,n=Math.round(Math.sqrt(a.length/3))-1;if((n+1)**2*3!==a.length)return null;return {mesh,a,n,x0:a[0],z0:a[2],x1:a[a.length-3],z1:a[a.length-1]};}).filter(Boolean);const ray=new T.Raycaster(),down=new T.Vector3(0,-1,0);
 return (x,z)=>{const e=entries.find(e=>x>=e.x0-1e-5&&x<=e.x1+1e-5&&z>=e.z0-1e-5&&z<=e.z1+1e-5);if(!e)return null;const {a,n,x0,x1,z0,z1}=e,fx=clamp((x-x0)/(x1-x0)*n,0,n),fz=clamp((z-z0)/(z1-z0)*n,0,n),i=Math.min(n-1,Math.floor(fx)),j=Math.min(n-1,Math.floor(fz)),u=fx-i,v=fz-j;
 if(i>0&&j>0&&i<n-1&&j<n-1){const k=(j*(n+1)+i)*3+1,A=a[k],B=a[k+3],C=a[k+3*(n+1)],D=a[k+3*(n+2)];return u+v<=1?A+(B-A)*u+(C-A)*v:D+(C-D)*(1-u)+(B-D)*(1-v);}
 // Seam triangles are not regular. Raycast only the one relevant tile.
 ray.set(new T.Vector3(x,500,z),down);return ray.intersectObject(e.mesh,false)[0]?.point.y??null;
 };}
function planTrees(m,meta,buf,records,p){const out=[],s=p.step,x0=Math.floor((p.cx-p.r)/s),x1=Math.ceil((p.cx+p.r)/s),z0=Math.floor((p.cz-p.r)/s),z1=Math.ceil((p.cz+p.r)/s);const cities=p.footprints?p.footprints.map(c=>[c.x,c.z,c.radius+.30*clamp(p.span/40,1,2.6)]):records.map(c=>[c.renderU*m.widthKm,c.renderV*m.depthKm,c.kind==='capital'?2.2:c.kind==='city'?1.75:1.1]).filter(c=>Math.abs(c[0]-p.cx)<p.r+5&&Math.abs(c[1]-p.cz)<p.r+5);
 for(let j=z0;j<=z1;j++)for(let i=x0;i<=x1;i++){const x=(i+.15+.7*hash(i,j,1))*s,z=(j+.15+.7*hash(i,j,2))*s;if(Math.abs(x-p.cx)>p.r||Math.abs(z-p.cz)>p.r)continue;const [f,a,land]=coverAt(m,meta,buf,x,z),[forest,farm]=landscapeMix(f,a,x,z);if(land<.99||forest<.12||hash(i,j,9)<.85*farmPriority(f,a)||hash(i,j,3)>Math.min(.98,forest*2.30)*(1-.52*farm)||cities.some(c=>Math.hypot(x-c[0],z-c[1])<c[2]))continue;out.push({x,z,h:hash(i,j,4),type:hash(i,j,5)<(.27+.38*(1-z/m.depthKm))?'pine':'broad',seed:hash(i,j,7),priority:hash(i,j,6)+.85*Math.max(Math.abs(x-p.cx),Math.abs(z-p.cz))/p.r});}
 out.sort((a,b)=>a.priority-b.priority);return out.slice(0,p.treeLimit);}
// Densify each original polyline and form shared left/right vertices at every joint.
// Limit miter length at sharp turns; don't invent links across distinct source records.
function ribbon(points,maxLen,halfWidth){
 const pp=[];for(const a of points){if(!pp.length){pp.push(a.slice());continue;}const b=pp[pp.length-1],dx=a[0]-b[0],dz=a[1]-b[1],len=Math.hypot(dx,dz);if(len<1e-7)continue;const n=Math.ceil(len/maxLen);for(let k=1;k<=n;k++)pp.push([b[0]+dx*k/n,b[1]+dz*k/n]);}
 if(pp.length<2)return [];
 const normal=(a,b)=>{const dx=b[0]-a[0],dz=b[1]-a[1],l=Math.hypot(dx,dz);return [-dz/l,dx/l];};
 return pp.map((p,i)=>{const a=normal(pp[Math.max(0,i-1)],pp[Math.max(1,i)]),b=normal(pp[Math.min(pp.length-2,i)],pp[Math.min(pp.length-1,i+1)]);let nx=a[0]+b[0],nz=a[1]+b[1],l=Math.hypot(nx,nz);if(l<1e-5){nx=b[0];nz=b[1];l=1;}nx/=l;nz/=l;const w=halfWidth/Math.max(.5,nx*b[0]+nz*b[1]);return {center:p,left:[p[0]+nx*w,p[1]+nz*w],right:[p[0]-nx*w,p[1]-nz*w]};});
}
// Optional visual repair only for explicitly reviewed lake records; no raw DEM mutation.
// Shared global coordinate function keeps common LOD edge vertices identical.
function shoreAdjuster(m,lakes){const selected=lakes.filter(l=>l.shoreCorrection&&l.shoreBlendMapKm>0);return (x,y,z)=>{let best=null;for(const l of selected){const [x0,z0,x1,z1]=l.bounds,r=l.shoreBlendMapKm;if(x<x0-r||x>x1+r||z<z0-r||z>z1+r)continue;let inside=false,min=Infinity;const p=l.outline;for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[j],b=p[i],dx=b[0]-a[0],dz=b[1]-a[1],den=dx*dx+dz*dz,t=den?clamp(((x-a[0])*dx+(z-a[1])*dz)/den,0,1):0;min=Math.min(min,Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz));if((a[1]>z)!==(b[1]>z)&&x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])inside=!inside;}if(!inside&&min>=r)continue;const u=inside?0:clamp(min/r,0,1),w=1-u*u*(3-2*u),level=l.surfaceApproxM*m.verticalScale/1000-.035;if(!best||w>best.w)best={w,level};}return best?y+(best.level-y)*best.w:y;};}
// Distance from mapped shoreline, not actual water depth. Stable in world coordinates.
function shoreDistance(ring,x,z){let best=Infinity;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[j],b=ring[i],dx=b[0]-a[0],dz=b[1]-a[1],den=dx*dx+dz*dz,t=den?clamp(((x-a[0])*dx+(z-a[1])*dz)/den,0,1):0;best=Math.min(best,Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz));}return best;}
function lakeColor(ring,x,z){const f=smoothRange(0,2.2,shoreDistance(ring,x,z)),wave=2.6*Math.sin(x*4.3+z*1.7)*Math.cos(z*3.1-x*.7);return [Math.round(92-45*f+wave),Math.round(155-54*f+wave),Math.round(155-22*f+wave)];}
function lakeGeometry(T,m,lakes,p){const positions=[],colors=[],stats={lakes:0,lakeTriangles:0};
 const candidates=[];for(const lake of lakes){const b=lake.bounds;if(b[0]>p.cx+p.r||b[2]<p.cx-p.r||b[1]>p.cz+p.r||b[3]<p.cz-p.r)continue;const ring=lake.outline.slice();if(ring.length>1&&Math.hypot(ring[0][0]-ring.at(-1)[0],ring[0][1]-ring.at(-1)[1])<1e-7)ring.pop();if(ring.length<3||!Number.isFinite(lake.surfaceApproxM))continue;const faces=T.ShapeUtils.triangulateShape(ring.map(a=>new T.Vector2(...a)),[]);if(faces.length)candidates.push({lake,ring,faces});}
 let remaining=candidates.reduce((n,v)=>n+v.faces.length,0);const midpoint=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];
 for(const {lake,ring,faces} of candidates){remaining-=faces.length;let level=lake.sourceId&&p.span<=160?3:1;while(level>0&&stats.lakeTriangles+faces.length*4**level+remaining>30000)level--;if(stats.lakeTriangles+faces.length+remaining>30000)continue;const y=lake.surfaceApproxM*m.verticalScale/1000+.018;
 function emit(a,b,c,n){if(n){const ab=midpoint(a,b),bc=midpoint(b,c),ca=midpoint(c,a);emit(a,ab,ca,n-1);emit(ab,b,bc,n-1);emit(ca,bc,c,n-1);emit(ab,bc,ca,n-1);return;}for(const v of [a,b,c]){positions.push(v[0],y,v[1]);colors.push(...lakeColor(ring,...v));}stats.lakeTriangles++;}
 for(const f of faces)emit(ring[f[0]],ring[f[1]],ring[f[2]],level);stats.lakes++;
 }return {positions,colors,stats};}
// Artistic species proxies, not historical vegetation records. Elevation is unexaggerated.
function speciesAt(m,v,y){const elev=y*1000/m.verticalScale;
 if(v.z/m.depthKm>.61&&elev<650&&v.seed>.87)return 'cypress';
 if(elev>1050&&v.seed>.24)return 'pine';return v.type;}
function lakeContains(lakes,x,z){for(const l of lakes){const b=l.bounds;if(x<b[0]||x>b[2]||z<b[1]||z>b[3])continue;let hit=false;const p=l.outline;for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[i],c=p[j];if((a[1]>z)!==(c[1]>z)&&x<(c[0]-a[0])*(z-a[1])/(c[1]-a[1])+a[0])hit=!hit;}if(hit)return true;}return false;}
// Irregular closed, tapered crown meshes. All heights and radii in symbolic map km.
function treeMesh(type,lod,H,seed,tone){const positions=[],colors=[],n=lod===2?7:lod===1?5:4,rot=seed*6.2831853;
 const rgb=type==='pine'?[39+tone*18,77+tone*30,50+tone*10]:type==='cypress'?[42+tone*10,83+tone*20,49]:[55+tone*26,98+tone*30,46+tone*15];
 const tri=(a,b,c,col)=>{positions.push(...a,...b,...c);for(let j=0;j<3;j++)colors.push(...col.map(x=>Math.max(0,Math.min(255,Math.round(x)))));};
 function shell(rings,cx,cz,sides,color,phase=0,jitter=.12){const vs=rings.map(([height,r],j)=>Array.from({length:sides},(_,k)=>{const a=k*2*Math.PI/sides+rot+phase+(j%2)*.15,rad=r*(1+jitter*Math.sin(k*8.71+seed*29+j*2.3));return [cx+rad*Math.cos(a),height,cz+rad*Math.sin(a)];}));
 for(let j=1;j<vs.length;j++)for(let k=0;k<sides;k++){const a=vs[j-1][k],b=vs[j-1][(k+1)%sides],c=vs[j][k],d=vs[j][(k+1)%sides],shade=.80+.18*j/(vs.length-1)+.12*Math.cos(k*2*Math.PI/sides+rot),col=color.map(v=>v*shade);if(rings[j-1][1]>0)tri(a,b,c,col);if(rings[j][1]>0)tri(c,b,d,col);}}
 if(lod>0)shell([[0,H*.037],[H*.52,H*.025]],0,0,4,[103,76,47],0,0);
 if(type==='pine'){const levels=lod===0?2:3;for(let j=0;j<levels;j++){const h=H*(.19+j*.21),r=H*(.39-j*.08);shell([[h,0],[h+H*.045,r],[h+H*(.52-j*.025),0]],0,0,n,rgb,j*.31,.13);}}
 else if(type==='cypress'){shell([[H*.13,0],[H*.30,H*.14],[H*.64,H*.15],[H,0]],0,0,n,rgb,0,.09);}
 else {const R=H*.49;shell([[H*.26,0],[H*.49,R],[H*.76,R*.81],[H,0]],0,0,n,rgb,0,.20);
 if(lod===2){for(let j=0;j<2;j++){const a=rot+j*2.5;const r=R*.58;shell([[H*.43,0],[H*.61,r],[H*.84,0]],Math.cos(a)*R*.67,Math.sin(a)*R*.67,5,rgb.map(v=>v*(j?.94:1.07)),a,.19);}}}
 return {positions,colors};}
// Render-only crossing proxies on existing road/river line intersections. Never create new route records.
function crossing(a,b,c,d){const rx=b[0]-a[0],rz=b[1]-a[1],sx=d[0]-c[0],sz=d[1]-c[1],den=rx*sz-rz*sx;if(Math.abs(den)<1e-8)return null;const x=c[0]-a[0],z=c[1]-a[1],t=(x*sz-z*sx)/den,u=(x*rz-z*rx)/den,l=Math.hypot(rx,rz),sin=Math.abs(den)/(l*Math.hypot(sx,sz));if(t<0||t>1||u<0||u>1||sin<.48)return null;return {x:a[0]+t*rx,z:a[1]+t*rz,dx:rx/l,dz:rz/l,sin};}
function roadStyle(kind,span){const s=Art.profile.roadStyles[kind];return s?{wide:s.halfWidth*clamp(span/40,1,4),edge:Art.rgb(s.edge),surface:Art.rgb(s.surface)}:null;}
function bridgePlans(m,meta,buf,paths,p,sample){if(p.span>75)return [];const rivers=paths.filter(q=>q.kind==='river'),roads=paths.filter(q=>q.kind==='main'||q.kind==='road'),out=[];const occupied=(x,z,r)=>(p.footprints||[]).some(v=>Math.hypot(x-v.x,z-v.z)<v.radius+r);const candidates=[];
 for(const r of rivers)for(const q of roads){if(r.bounds[0]>q.bounds[2]||r.bounds[2]<q.bounds[0]||r.bounds[1]>q.bounds[3]||r.bounds[3]<q.bounds[1])continue;for(let i=1;i<r.pts.length;i++)for(let j=1;j<q.pts.length;j++){const a=q.pts[j-1],b=q.pts[j],c=r.pts[i-1],d=r.pts[i];if(Math.max(a[0],b[0])<Math.min(c[0],d[0])||Math.min(a[0],b[0])>Math.max(c[0],d[0])||Math.max(a[1],b[1])<Math.min(c[1],d[1])||Math.min(a[1],b[1])>Math.max(c[1],d[1]))continue;const v=crossing(a,b,c,d);if(v&&Math.abs(v.x-p.cx)<p.r&&Math.abs(v.z-p.cz)<p.r)candidates.push({...v,road:q.id,river:r.id,major:q.kind==='main'});}}
 candidates.sort((a,b)=>Number(b.major)-Number(a.major)||Math.hypot(a.x-p.cx,a.z-p.cz)-Math.hypot(b.x-p.cx,b.z-p.cz)||a.road.localeCompare(b.road));
 for(const v of candidates){if(out.length>=48)break;const half=.16/v.sin,wide=roadStyle(v.major?'main':'road',p.span).wide,reach=half+.12;if(occupied(v.x,v.z,reach)||out.some(b=>Math.hypot(v.x-b.x,v.z-b.z)<.46))continue;const ends=[-reach,-half,0,half,reach].map(t=>[v.x+t*v.dx,v.z+t*v.dz]);if(ends.some(([x,z])=>coverAt(m,meta,buf,x,z)[2]<.99||lakeContains(p.lakes||[],x,z)))continue;const ys=ends.map(([x,z])=>sample(x,z));if(ys.some(y=>y===null||!Number.isFinite(y))||Math.max(...ys)-Math.min(...ys)>.21)continue;const deck=Math.max(...ys)+.067;if(deck-Math.min(ys[0],ys[4])>.19)continue;out.push({...v,half,wide,ends,ys,deck});}
 return out;}
function bridgeMesh(b){const positions=[],colors=[];const v=(t,x,y)=>[b.x+b.dx*t-b.dz*x,y,b.z+b.dz*t+b.dx*x];function tri(a,b,c,col){positions.push(...a,...b,...c);for(let i=0;i<3;i++)colors.push(...col);}function quad(a,b,c,d,col){tri(a,b,c,col);tri(a,c,d,col);}const L=b.half,R=b.wide,D=b.deck;quad(v(-L,-R,D),v(L,-R,D),v(L,R,D),v(-L,R,D),[179,165,142]);for(const side of [-1,1]){const x=R*side;quad(v(-L,x,D-.045),v(L,x,D-.045),v(L,x,D+.033),v(-L,x,D+.033),[126,119,108]);quad(v(-L,x,D+.033),v(L,x,D+.033),v(L,x-side*.015,D+.033),v(-L,x-side*.015,D+.033),[201,187,164]);}for(const side of [-1,1]){const t=side*(L+.12),u=side*L,y=b.ys[side===-1?0:4]+.035;quad(v(t,-R,y),v(u,-R,D),v(u,R,D),v(t,R,y),[176,154,117]);}return {positions,colors};}
function geometry(T,m,meta,buf,paths,records,p,terrain){const sample=groundSampler(T,terrain),positions=[],colors=[],treePositions=[],treeColors=[],stats={trees:0,roadSegments:0,riverSegments:0,triangles:0,bridges:0};
 function tri(a,b,c,color,pos=positions,col=colors){pos.push(...a,...b,...c);for(let i=0;i<3;i++)col.push(...color);}
 const nearby=paths.filter(q=>q.bounds[0]<=p.cx+p.r&&q.bounds[2]>=p.cx-p.r&&q.bounds[1]<=p.cz+p.r&&q.bounds[3]>=p.cz-p.r).filter(q=>q.kind!=='track'||p.span<=75).sort((a,b)=>(a.kind==='river'?0:a.kind==='main'?1:a.kind==='road'?2:3)-(b.kind==='river'?0:b.kind==='main'?1:b.kind==='road'?2:3)||a.id.localeCompare(b.id));
 const bridges=bridgePlans(m,meta,buf,nearby,p,sample);const used=new Map();function occupy(x,z,r=.10){for(let j=Math.floor((z-r)/.25);j<=Math.floor((z+r)/.25);j++)for(let i=Math.floor((x-r)/.25);i<=Math.floor((x+r)/.25);i++){if(Math.hypot((i+.5)*.25-x,(j+.5)*.25-z)<=r+.177)used.set(`${i},${j}`,true);}}
 let segments=0;const maxLen=p.span<=75?.17:p.span<=180?.42:1.0;
 for(const q of nearby){if(segments>=p.segmentLimit)break;const isRiver=q.kind==='river',style=roadStyle(q.kind,p.span),wide=isRiver?.067*clamp(p.span/40,1,4):style.wide;const rr=ribbon(q.pts,maxLen,wide*(isRiver?1.38:1));
 // Each section is sampled once; its exact 3D vertices are reused by adjacent sections.
 const sections=rr.map(v=>{const [x,z]=v.center;if(Math.abs(x-p.cx)>p.r+maxLen||Math.abs(z-p.cz)>p.r+maxLen)return null;if(q.kind!=='river'&&coverAt(m,meta,buf,x,z)[2]<.99)return null;const fractions=isRiver?[0,.19,.81,1]:[0,.18,.82,1];const corners=fractions.map(t=>{const x=v.left[0]+(v.right[0]-v.left[0])*t,z=v.left[1]+(v.right[1]-v.left[1])*t;const y=sample(x,z);return y===null?null:[x,y+.028+wide*.08,z];});return corners.some(v=>v===null)?null:corners;});
 for(let i=1;i<rr.length&&segments<p.segmentLimit;i++){const a=sections[i-1],b=sections[i];if(!a||!b)continue;const x=(rr[i-1].center[0]+rr[i].center[0])/2,z=(rr[i-1].center[1]+rr[i].center[1])/2;if(Math.abs(x-p.cx)>p.r||Math.abs(z-p.cz)>p.r)continue;if(q.kind!=='river'&&(coverAt(m,meta,buf,x,z)[2]<.99||(p.footprints||[]).some(c=>Math.hypot(x-c.x,z-c.z)<c.radius*.78)))continue;for(let k=0;k<a.length-1;k++){const tone=isRiver?(k===1?[48,116,147]:[109,145,115]):(k===1?style.surface:style.edge);tri(a[k],a[k+1],b[k],tone);tri(b[k],a[k+1],b[k+1],tone);}segments++;occupy(x,z,wide+maxLen*.5+.08);if(q.kind==='river')stats.riverSegments++;else stats.roadSegments++;}
 }
 for(const b of bridges){const g=bridgeMesh(b);positions.push(...g.positions);colors.push(...g.colors);stats.bridges++;for(const [x,z] of b.ends)occupy(x,z);}
 const trees=planTrees(m,meta,buf,records,p);stats.species={pine:0,broad:0,cypress:0};stats.treeTriangles=0;
 for(const v of trees){if(used.has(`${Math.floor(v.x/.25)},${Math.floor(v.z/.25)}`))continue;const y=sample(v.x,v.z);if(y===null||lakeContains(p.lakes||[],v.x,v.z))continue;
 const type=speciesAt(m,v,y),lod=p.span<=70?2:p.span<=160?1:0;
 const H=(.24+.23*v.h)*clamp(p.span/40,1,2.6),g=treeMesh(type,lod,H,v.seed,v.h);
 if(stats.treeTriangles+g.positions.length/9>(p.treeTriangleLimit||420000))continue;
 for(let k=0;k<g.positions.length;k+=3)treePositions.push(g.positions[k]+v.x,g.positions[k+1]+y,g.positions[k+2]+v.z);
 for(const c of g.colors)treeColors.push(c);stats.treeTriangles+=g.positions.length/9;stats.species[type]++;stats.trees++;}
 stats.triangles=(positions.length+treePositions.length)/9;return {positions,colors,treePositions,treeColors,stats};}
function create(T,scene,m,meta,buf,paths,records,lakes=[]){const group=new T.Group();scene.add(group);const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:1,side:T.DoubleSide}),roadMat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide});const waterMat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide});const fadeTrees=Art.fadeMaterial(mat),fadeRoads=Art.fadeMaterial(roadMat);let signature='',last={trees:0,roadSegments:0,riverSegments:0,triangles:0};
 const treeMat=()=>mat;
 function clear(){for(const c of group.children.slice()){group.remove(c);c.geometry.dispose();}}
 function mesh(pos,col,mat){if(!pos.length)return;const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}),3));g.computeVertexNormals();g.computeBoundingSphere();const obj=new T.Mesh(g,mat);obj.userData.dcNoCast=mat!==treeMat();group.add(obj);}
 return {update(cx,cz,span,aspect,terrain,enabled,footprints){const a=Art.visibility(span);fadeTrees(a.trees);fadeRoads(a.roads);group.visible=enabled&&span<=420;if(!group.visible)return {trees:0,roadSegments:0,riverSegments:0,triangles:0};const p=cameraPlan(cx,cz,span,aspect);p.span=span<=70?50:span<=160?120:320;p.footprints=footprints;p.lakes=lakes.filter(l=>l.bounds[0]<=p.cx+p.r&&l.bounds[2]>=p.cx-p.r&&l.bounds[1]<=p.cz+p.r&&l.bounds[3]>=p.cz-p.r);const sig=[p.cx,p.cz,p.r,p.step,p.span,JSON.stringify(footprints||null),...terrain.map(t=>t.geometry.id)].join('/');if(signature===sig)return last;signature=sig;clear();const g=geometry(T,m,meta,buf,paths,records,p,terrain);mesh(g.positions,g.colors,roadMat);mesh(g.treePositions,g.treeColors,mat);const water=lakeGeometry(T,m,lakes,p);mesh(water.positions,water.colors,waterMat);Object.assign(g.stats,water.stats);g.stats.triangles+=water.stats.lakeTriangles;return last=g.stats;},dispose(){clear();scene.remove(group);mat.dispose();roadMat.dispose();waterMat.dispose();}};}
const header=`uniform sampler2D dcCover; uniform sampler2D dcFields; uniform float dcLandscapeWeight; uniform float dcFarmWeight; uniform vec3 dcAtlasShallow; uniform vec3 dcAtlasDeep; uniform vec3 dcForestPigment; uniform vec3 dcFarmPigment; uniform sampler2D dcInlandWater; uniform float dcLandscapeEnabled; uniform float dcRiverRaster;`;
const body=`
#ifdef USE_MAP
 vec2 lcWorld=vec2(vUv.x,1.0-vUv.y)*dcSize;
 vec3 lcMask=texture2D(dcCover,vUv).rgb;
 vec2 lcFarmUV=mat2(0.94,-0.342,0.342,0.94)*lcWorld/14.0;
 vec3 lcField=texture2D(dcFields,vec2(lcFarmUV.x,-lcFarmUV.y)).rgb;
 // broad map-aligned palette gradient, not a reconstruction of historic crop geography
 float lcWarm=smoothstep(.38,.77,lcWorld.y/dcSize.y);
 lcField*=mix(vec3(.94,1.03,1.05),vec3(1.08,1.00,.90),lcWarm);
 lcField=mix(lcField,dcFarmPigment,.10);
 float lcFarmPriority=smoothstep(.06,.30,lcMask.g-.65*lcMask.r);
 float lcFade=dcLandscapeWeight*texture2D(dcMask,vUv).r;
 // Map-aligned coherent grove texture, fading at continental scale.
 float lcX=lcWorld.x,lcZ=lcWorld.y;
 float lcGrove=smoothstep(.28,.70,.50+.22*sin(lcX*1.37+lcZ*.38)*sin(lcZ*1.19-lcX*.31)+.17*sin(lcX*.47-lcZ*.83)+.10*cos(lcX*2.93+lcZ*2.41));
 float lcGroveFade=1.0-smoothstep(.15,.95,length(fwidth(lcWorld)));
 float lcWood=clamp(lcMask.r*1.30,0.0,1.0)*mix(.56,.12+.88*lcGrove,lcGroveFade);
 float lcFarm=clamp(lcMask.g*1.18*(1.0-.86*lcWood),0.0,1.0);
 vec3 lcN=dcNormal;
 float lcLight=clamp(.62+.52*dot(lcN,normalize(dcSunDir)),.48,1.15);
 float lcSlope=1.0-smoothstep(.08,.48,1.0-lcN.y);
 // Independent woodland pigment, shaded by the terrain.
 vec3 lcForest=mix(dcForestPigment*.48,dcForestPigment*1.18,lcGrove)*lcLight;
 float lcCrown=sin(lcX*10.7+sin(lcZ*5.3))*sin(lcZ*11.3+sin(lcX*4.7));
 float lcCrownFade=1.0-smoothstep(.055,.30,length(fwidth(lcWorld)));
 lcForest*=1.0+lcCrown*.15*lcCrownFade;
 float lcArt=dcArtReady*dcEnabled;
 vec3 lcLegacyForest=diffuseColor.rgb*vec3(.24,.43,.27);
 float lcWoodArt=smoothstep(.15,.58,lcMask.r)*mix(.82,.32+.68*lcGrove,lcGroveFade)*(1.0-.78*lcFarmPriority);
 diffuseColor.rgb=mix(diffuseColor.rgb,mix(lcLegacyForest,lcForest,lcArt),mix(lcWood,lcWoodArt,lcArt)*lcFade*.97);
 float lcFarmArt=smoothstep(.06,.36,lcMask.g)*(1.0-.85*lcWoodArt);
 float lcPhysicalSlope=length(lcN.xz)/(max(.03,lcN.y)*dcVerticalScale);
 float lcFarmSlope=1.0-smoothstep(.10,.28,lcPhysicalSlope);
 diffuseColor.rgb=mix(diffuseColor.rgb,lcField*lcLight,mix(lcFarm*lcSlope,lcFarmArt*lcFarmSlope,lcArt)*dcFarmWeight*texture2D(dcMask,vUv).r*.96);
#endif
`;
const waterBody=`
#ifdef USE_MAP
 vec3 dcWet=texture2D(dcInlandWater,vUv).rgb;
 float dcLake=smoothstep(.12,.75,dcWet.r);
 float dcRiver=smoothstep(.08,.65,dcWet.g)*.92*dcRiverRaster;
 float dcSeaMask=1.0-smoothstep(.12,.65,texture2D(dcMask,vUv).r);
 float dcDepthProxy=smoothstep(0.0,1.0,dcWet.b);
 vec3 dcWaterTint=mix(vec3(.102,.315,.326),vec3(.027,.132,.208),dcDepthProxy);
 vec3 dcSeaTint=mix(vec3(.083,.282,.303),vec3(.022,.105,.177),dcDepthProxy);
 vec3 dcAtlasSea=mix(dcAtlasShallow,dcAtlasDeep,dcDepthProxy);
 dcSeaTint=mix(dcSeaTint,dcAtlasSea,dcStrategicFar*dcEnabled);
 diffuseColor.rgb=mix(diffuseColor.rgb,dcSeaTint,dcLandscapeEnabled*dcSeaMask);
 diffuseColor.rgb=mix(diffuseColor.rgb,dcWaterTint,dcLandscapeEnabled*dcLake);
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.043,.175,.260),dcLandscapeEnabled*dcRiver*(1.0-dcLake)*(1.0-dcSeaMask));
#endif
`;
async function install(T,renderer,mat){const loader=new T.TextureLoader(),[cover,fields,water]=await Promise.all([loader.loadAsync('landscape/cover.png'),loader.loadAsync('landscape/fields.png'),loader.loadAsync('water_art/water.png')]);if(water.image.width>renderer.capabilities.maxTextureSize||water.image.height>renderer.capabilities.maxTextureSize){const canvas=document.createElement('canvas'),scale=Math.min(renderer.capabilities.maxTextureSize/water.image.width,renderer.capabilities.maxTextureSize/water.image.height);canvas.width=Math.floor(water.image.width*scale);canvas.height=Math.floor(water.image.height*scale);canvas.getContext('2d').drawImage(water.image,0,0,canvas.width,canvas.height);water.image=canvas;water.needsUpdate=true;}water.encoding=T.LinearEncoding;water.anisotropy=Math.min(16,renderer.capabilities.getMaxAnisotropy());cover.encoding=T.LinearEncoding;fields.encoding=T.sRGBEncoding;fields.wrapS=fields.wrapT=T.RepeatWrapping;fields.anisotropy=Math.min(16,renderer.capabilities.getMaxAnisotropy());const uniforms={dcFarmPigment:{value:new T.Vector3(...Art.linear(Art.profile.palette.farm))},dcFarmWeight:{value:1},dcAtlasShallow:{value:new T.Vector3(...Art.linear(Art.profile.palette.shallowSea))},dcAtlasDeep:{value:new T.Vector3(...Art.linear(Art.profile.palette.deepSea))},dcForestPigment:{value:new T.Vector3(...Art.linear(Art.profile.palette.forest))},dcCover:{value:cover},dcFields:{value:fields},dcLandscapeWeight:{value:1},dcInlandWater:{value:water},dcLandscapeEnabled:{value:1},dcRiverRaster:{value:0}};const prior=mat.onBeforeCompile,key=mat.customProgramCacheKey();mat.onBeforeCompile=s=>{prior(s);Object.assign(s.uniforms,uniforms);if(!s.fragmentShader.includes(MapDetail.shaderBody))throw Error('landscape shader anchor missing');const anchor=typeof PoliticalLayer!=='undefined'&&s.fragmentShader.includes(PoliticalLayer.body)?PoliticalLayer.body:MapDetail.shaderBody;s.fragmentShader=header+s.fragmentShader.replace(anchor,anchor+waterBody).replace(MapDetail.shaderBody,MapDetail.shaderBody+body);};mat.customProgramCacheKey=()=>key+'-landscape023-atlas';mat.needsUpdate=true;return {set(span,on){const a=Art.weights(span);uniforms.dcLandscapeWeight.value=on?a.wood:0;uniforms.dcFarmWeight.value=on?a.farm:0;uniforms.dcLandscapeEnabled.value=on?1:0;uniforms.dcRiverRaster.value=on?a.riverRaster:0;}};}
return {roadStyle,crossing,bridgePlans,bridgeMesh,farmPriority,shoreDistance,lakeColor,treeMesh,speciesAt,lakeContains,hash,coverAt,groveAt,landscapeMix,cameraPlan,groundSampler,planTrees,ribbon,shoreAdjuster,lakeGeometry,geometry,create,install,waterBody};});
