/* Shared browser/Node terrain core. All x/z positions use global lattice indices. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.TerrainLOD=api})(globalThis,function(){
'use strict';
const key=(x,z)=>`${x}_${z}`;
function plan(m,cx,cz,span){
 const tiles=[],w=m.widthKm/m.tilesX,d=m.depthKm/m.tilesZ;let total=0,refined=0;
 for(let z=0;z<m.tilesZ;z++)for(let x=0;x<m.tilesX;x++){
  const dx=Math.max(0,Math.abs((x+.5)*w-cx)-w/2),dz=Math.max(0,Math.abs((z+.5)*d-cz)-d/2),dist=Math.hypot(dx,dz);
  // Approximate projected detail demand; distance fades detail toward peripheral tiles.
  const effective=Math.max(span,dist*2.4),target=effective<260?256:effective<650?128:effective<1500?64:effective<3300?32:16;
  tiles.push({x,z,id:key(x,z),dist,target,n:m.coarse});total+=2*m.coarse*m.coarse;
 }
 tiles.sort((a,b)=>a.dist-b.dist||a.z-b.z||a.x-b.x);
 for(const t of tiles){if(t.target===m.coarse||refined>=m.cacheLimit)continue;for(let n=t.target;n>m.coarse;n/=2){const add=2*(n*n-m.coarse*m.coarse);if(total+add<=m.triangleBudget){t.n=n;total+=add;refined++;break;}}}
 return {tiles,upperTriangles:total,refined};
}
function coarseTile(m,base,x,z){const n=m.coarse,w=m.tilesX*n+1,arr=new Int16Array((n+1)**2);for(let j=0;j<=n;j++)for(let i=0;i<=n;i++)arr[j*(n+1)+i]=base[(z*n+j)*w+x*n+i];return arr;}
function neighbors(map,t){return [map.get(key(t.x,t.z-1))?.n??t.n,map.get(key(t.x+1,t.z))?.n??t.n,map.get(key(t.x,t.z+1))?.n??t.n,map.get(key(t.x-1,t.z))?.n??t.n];}
function geometry(m,t,heights,sourceN,adj){
 const n=t.n,L=n+1,step=sourceN/n,N=m.segments,globalStep=N/n,gw=m.tilesX*N,gd=m.tilesZ*N;
 if(!Number.isInteger(step)||heights.length!==(sourceN+1)**2)throw Error('invalid tile data');
 const pos=new Float32Array(L*L*3),uv=new Float32Array(L*L*2),indices=[];
 for(let j=0;j<=n;j++)for(let i=0;i<=n;i++){const k=j*L+i,u=(t.x*N+i*globalStep)/gw,v=(t.z*N+j*globalStep)/gd;const x=u*m.widthKm,z=v*m.depthKm,y=heights[j*step*(sourceN+1)+i*step]*m.verticalScale/1000;pos.set([x,m.shoreAdjust?m.shoreAdjust(x,y,z):y,z],k*3);uv.set([u,1-v],k*2);}
 // Interior regular grid plus four non-overlapping trapezoidal transition strips.
 // Each strip zips the coarse outer edge to the fine inner row. Corners share diagonals.
 function tri(a,b,c){indices.push(a,b,c);}
 for(let j=1;j<n-1;j++)for(let i=1;i<n-1;i++){let a=j*L+i,b=a+1,c=a+L,d=c+1;tri(a,c,b);tri(b,c,d);}
 for(let side=0;side<4;side++){
  const stride=n/Math.min(n,adj[side]);
  function at(x,z){if(side===1)return x*L+n-z;if(side===2)return (n-z)*L+n-x;if(side===3)return (n-x)*L+z;return z*L+x;}
  let o=0,i=1;
  while(o<n||i<n-1){if(o<n&&(i===n-1||o+stride<=i+1)){tri(at(o,0),at(i,1),at(o+stride,0));o+=stride;}else{tri(at(o,0),at(i,1),at(i+1,1));i++;}}
 }
 return {pos,uv,indices:new Uint32Array(indices)};
}
return {key,plan,coarseTile,neighbors,geometry};});
