/* MAP-006 near terrain: one parent replaced atomically by 4x4 child tiles. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.NearTerrain=api})(globalThis,function(){
'use strict';
const S=4,N=256,F=S*N;
function select(m,manifest,cx,cz,span){if(!manifest||span>180)return null;const x=Math.min(m.tilesX-1,Math.max(0,Math.floor(cx/m.widthKm*m.tilesX))),z=Math.min(m.tilesZ-1,Math.max(0,Math.floor(cz/m.depthKm*m.tilesZ)));return manifest.parents.find(p=>p.x===x&&p.z===z)||null;}
function children(m,p,cx,cz,span){let a=[],w=m.widthKm/m.tilesX/S,d=m.depthKm/m.tilesZ/S;const budget=m.triangleBudget-2*m.coarse*m.coarse*(m.tilesX*m.tilesZ-1);let count=2*16*16*S*S;
 for(let j=0;j<S;j++)for(let i=0;i<S;i++){let x=p.x*S+i,z=p.z*S+j,dist=Math.hypot(Math.max(0,Math.abs((x+.5)*w-cx)-w/2),Math.max(0,Math.abs((z+.5)*d-cz)-d/2));let e=Math.max(span,dist*2.6),target=e<=90?256:e<=180?128:e<=350?64:e<=650?32:16;a.push({x,z,i,j,id:`${x}_${z}`,dist,target,n:16});}
 a.sort((a,b)=>a.dist-b.dist||a.z-b.z||a.x-b.x);for(const t of a)for(let n=t.target;n>16;n/=2){let add=2*(n*n-256);if(count+add<=budget){count+=add;t.n=n;break;}}
 const map=new Map(a.map(t=>[t.id,t]));for(const t of a)t.adj=[[0,-1],[1,0],[0,1],[-1,0]].map(([dx,dz])=>map.get(`${t.x+dx}_${t.z+dz}`)?.n??m.coarse/S);
 return {tiles:a,upperTriangles:count+2*m.coarse*m.coarse*(m.tilesX*m.tilesZ-1)};
}
function childData(parent,t){if(parent.length!==(F+1)**2)throw Error('near parent length');const n=t.n,step=N/n,buf=new Int16Array((n+1)**2);for(let j=0;j<=n;j++)for(let i=0;i<=n;i++)buf[j*(n+1)+i]=parent[(t.j*N+j*step)*(F+1)+t.i*N+i*step];return buf;}
function checkBoundary(m,p,parent,base){if(parent.length!==(F+1)**2)return false;const w=m.tilesX*m.coarse+1,c=m.coarse,step=F/c;for(let i=0;i<=c;i++){if(parent[i*step]!==base[p.z*c*w+p.x*c+i]||parent[F*(F+1)+i*step]!==base[(p.z+1)*c*w+p.x*c+i]||parent[i*step*(F+1)]!==base[(p.z*c+i)*w+p.x*c]||parent[i*step*(F+1)+F]!==base[(p.z*c+i)*w+(p.x+1)*c])return false;}return true;}
function meshManifest(m){return {...m,tilesX:m.tilesX*S,tilesZ:m.tilesZ*S,segments:N};}
function sample(m,p,arr,u,v){let a=Math.max(0,Math.min(F,(u*m.tilesX-p.x)*F)),b=Math.max(0,Math.min(F,(v*m.tilesZ-p.z)*F)),i=Math.min(F-1,Math.floor(a)),j=Math.min(F-1,Math.floor(b)),dx=a-i,dz=b-j,k=j*(F+1)+i;return ((arr[k]*(1-dx)+arr[k+1]*dx)*(1-dz)+(arr[k+F+1]*(1-dx)+arr[k+F+2]*dx)*dz)*m.verticalScale/1000;}
return {select,children,childData,checkBoundary,meshManifest,sample};});
