/* MAP-012 local boundary detail; display-only political layers. Source polygons are mixed-date references. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PoliticalLayer=api})(globalThis,function(){
'use strict';const Art=typeof module==='object'&&module.exports?require('./art_profile.js'):globalThis.MapArt;
function politicalTint(mode,span){return Art.tint(mode,span);}
const modes=['terrain','political','administration','reviewed'];
function level(span){return span>900?'l1':span>120?'l2':'local';}
function decode(a,b,span){const l1=a[1]+256*a[2],l2=b[0]+256*b[1],local=b[2],lev=level(span);return {polity:a[0],region:lev==='l1'?l1:lev==='local'&&local?local:l2,level:lev==='local'&&!local?'l2':lev};}
function describe(meta,a,b,span){const d=decode(a,b,span),p=meta.polities[d.polity],r=meta.regions[d.level][d.region];return {polity:d.polity===255?'旧底稿重叠争议（未定）':p?p.name:'未定归属 / 无底稿',region:r?`${r.name} · ${r.id}`:'未分配计算区',legacyOwner:r?.legacyOwner||null,status:'仅地图预览：旧政体疆界未经1450年验证；计算区非史实行政领地。'};}
function selectPatch(patches,x,z,span,ratio=.625,pitch=.92){
 if(![x,z,span,ratio,pitch].every(Number.isFinite)||span<=0||ratio<=0)return null;
 const radius=span*.5*Math.hypot(1,ratio/Math.max(.3,Math.sin(pitch)))+4;
 return patches.filter(p=>span<=p.maxSpan&&x-radius>=p.boundsKm[0]&&z-radius>=p.boundsKm[1]&&x+radius<=p.boundsKm[2]&&z+radius<=p.boundsKm[3]).sort((a,b)=>a.stepKm-b.stepKm)[0]||null;
}
function patchUV(p,u,v){const [x,y,w,h]=p.uv;return [(u-x)/w,(v-(1-y-h))/h];}
const header=`
uniform sampler2D dcPol; uniform sampler2D dcDistrict; uniform sampler2D dcPalette;
uniform sampler2D dcNearPol; uniform sampler2D dcNearDistrict; uniform sampler2D dcNearEdge;
uniform vec4 dcNearRect; uniform float dcNearOn; uniform float dcNearSize;
vec2 dcLocalUV(vec2 uv){return (uv-dcNearRect.xy)/dcNearRect.zw;}
bool dcLocalInside(vec2 uv){vec2 q=dcLocalUV(uv);return dcNearOn>0.5&&all(greaterThanEqual(q,vec2(0.0)))&&all(lessThan(q,vec2(1.0)));}
vec3 dcPolAt(vec2 uv){if(dcLocalInside(uv))return texture2D(dcNearPol,dcLocalUV(uv)).rgb;return texture2D(dcPol,clamp(uv,0.0,1.0)).rgb;}
vec3 dcDistrictAt(vec2 uv){if(dcLocalInside(uv))return texture2D(dcNearDistrict,dcLocalUV(uv)).rgb;return texture2D(dcDistrict,clamp(uv,0.0,1.0)).rgb;}
uniform float dcZoneMix; uniform float dcPoliticalTint; uniform float dcAdminWeight; uniform int dcPoliticalMode; uniform int dcRegionLevel; uniform vec2 dcIdStep;
float dcByte(float x){return floor(x*255.0+0.5);}
float dcOwner(vec2 uv){return dcByte(dcPolAt(uv).r);}
float dcZone(vec2 uv){vec3 p=dcPolAt(uv);vec3 q=dcDistrictAt(uv);
 if(dcRegionLevel==1)return dcByte(p.g)+256.0*dcByte(p.b);
 float l=dcByte(q.b); if(dcRegionLevel==3&&l>0.0)return 4096.0+l;
 return dcByte(q.r)+256.0*dcByte(q.g);}
`;
const body=`
#ifdef USE_MAP
 vec2 dcLocalDeriv=fwidth(dcLocalUV(vUv))*dcNearSize;
 if(dcPoliticalMode>0){
  float landP=texture2D(dcMask,vUv).r;
  if(landP>0.5){
   float owner=dcOwner(vUv); vec3 old=diffuseColor.rgb;
   vec3 tint=owner==0.0?vec3(0.24,0.25,0.23):owner==255.0?vec3(0.49,0.29,0.19):texture2D(dcPalette,vec2((owner+0.5)/256.0,0.5/23.0)).rgb;
   float lum=dot(old,vec3(0.299,0.587,0.114));
   if(dcPoliticalMode==3){diffuseColor.rgb=mix(old,vec3(lum)*0.72+vec3(0.055),0.78);}
   else{
    float zone=dcZone(vUv); float shade=1.0;
    if(dcPoliticalMode==2&&zone>0.0&&owner>0.0&&owner<255.0){
     float zid=zone+(dcRegionLevel==1?4608.0:0.0);
     vec4 zonePigment=texture2D(dcPalette,vec2((mod(zid,256.0)+.5)/256.0,(floor(zid/256.0)+1.5)/23.0));
     tint=mix(tint,zonePigment.rgb,zonePigment.a*dcZoneMix);
    }
    diffuseColor.rgb=mix(old,tint*(0.76+0.49*clamp(lum,0.0,1.0))*shade*mix(1.0,dcAtlasRelief,0.95),dcPoliticalTint);
    if(dcLocalInside(vUv)){
     vec3 ds=texture2D(dcNearEdge,dcLocalUV(vUv)).rgb*63.75;
     float pixel=max(.12,length(dcLocalDeriv));
     float ow=1.0-smoothstep(max(.52,pixel*.65),max(.75,pixel*1.45),ds.r);
     float zd=dcRegionLevel==3?ds.b:ds.g;
     float zw=1.0-smoothstep(max(.58,pixel*.70),max(.90,pixel*1.65),zd);
     if(dcPoliticalMode==2){
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.13,.085,.035),zw*.87*dcAdminWeight);
      float inner=1.0-smoothstep(max(.30,pixel*.16),max(.56,pixel*.62),zd);
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.78,.57,.27),inner*.78*dcAdminWeight);
     }
     diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.065,.045,.025),ow*.93);
    }else{
    vec2 dx=dFdx(vUv)*1.0,dy=dFdy(vUv)*1.0;
    // Screen-relative offsets + one source texel prevent missing narrow boundaries.
    vec2 sx=length(dx)>length(dcIdStep)?dx:vec2(dcIdStep.x,0.0);
    vec2 sy=length(dy)>length(dcIdStep)?dy:vec2(0.0,dcIdStep.y);
    float edge=max(max(abs(dcOwner(vUv+sx)-owner),abs(dcOwner(vUv-sx)-owner)),max(abs(dcOwner(vUv+sy)-owner),abs(dcOwner(vUv-sy)-owner)));
    if(dcPoliticalMode==2){float ze=max(max(abs(dcZone(vUv+sx)-zone),abs(dcZone(vUv-sx)-zone)),max(abs(dcZone(vUv+sy)-zone),abs(dcZone(vUv-sy)-zone))); if(ze>0.0)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.65,.47,.20),0.82*dcAdminWeight);}
    if(edge>0.0)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(0.065,0.045,0.025),0.77);
    }
   }
  }
 }
#endif
`;
async function create(T,renderer,mat,meta){const loader=new T.TextureLoader();const [pol,dist]=await Promise.all([loader.loadAsync('politics/political_ids.png'),loader.loadAsync('politics/district_ids.png')]);
 if(renderer.capabilities.maxTextureSize<Math.max(meta.width,meta.height)){pol.dispose();dist.dispose();throw Error('GPU纹理上限不足，政治图层需要6144像素纹理');}
 for(const t of [pol,dist]){if(t.image.width!==meta.width||t.image.height!==meta.height)throw Error('政治纹理尺寸不符');t.encoding=T.LinearEncoding;t.minFilter=t.magFilter=T.NearestFilter;t.generateMipmaps=false;t.anisotropy=1;}
 const palette=new Uint8Array(256*23*4);for(const p of meta.polities){if(!p)continue;for(let k=0;k<3;k++)palette[p.index*4+k]=Math.round(255*(Art.country(p)[k]/255)**2.2);palette[p.index*4+3]=255;}
 for(let i=0;i<Art.profile.districtPalette.indices.length;i++){const j=Art.profile.districtPalette.indices[i];if(j<0)continue;const rgb=Art.linear(Art.profile.districtPalette.colors[j]),k=(256+i)*4;for(let c=0;c<3;c++)palette[k+c]=Math.round(rgb[c]*255);palette[k+3]=255;}
 const pal=new T.DataTexture(palette,256,23,T.RGBAFormat);pal.minFilter=pal.magFilter=T.NearestFilter;pal.needsUpdate=true;
 const uniforms={dcZoneMix:{value:0},dcAdminWeight:{value:1},dcNearPol:{value:pol},dcNearDistrict:{value:dist},dcNearEdge:{value:pol},dcNearRect:{value:new T.Vector4(0,0,1,1)},dcNearOn:{value:0},dcNearSize:{value:1},dcPoliticalTint:{value:0.80},dcPol:{value:pol},dcDistrict:{value:dist},dcPalette:{value:pal},dcPoliticalMode:{value:1},dcRegionLevel:{value:1},dcIdStep:{value:new T.Vector2(1/meta.width,1/meta.height)}};
 const prior=mat.onBeforeCompile,cache=mat.customProgramCacheKey();mat.onBeforeCompile=s=>{prior(s);Object.assign(s.uniforms,uniforms);if(!s.fragmentShader.includes(MapDetail.shaderBody))throw Error('基础材质接口不匹配');s.fragmentShader=header+s.fragmentShader.replace(MapDetail.shaderBody,MapDetail.shaderBody+body);};mat.customProgramCacheKey=()=>cache+'-politics023rc2';mat.needsUpdate=true;
 const canvas=document.createElement('canvas');canvas.width=canvas.height=1;const ctx=canvas.getContext('2d',{willReadFrequently:true});function pixel(t,u,v){const w=t.image.width,h=t.image.height,x=Math.max(0,Math.min(w-1,Math.floor(u*w))),y=Math.max(0,Math.min(h-1,Math.floor(v*h)));ctx.clearRect(0,0,1,1);ctx.drawImage(t.image,x,y,1,1,0,0,1,1);return ctx.getImageData(0,0,1,1).data;}
 let wanted=null,current=null,token=0,patches=[],failed=new Set(),redraw=()=>{};
 function clear(){uniforms.dcNearOn.value=0;uniforms.dcNearPol.value=pol;uniforms.dcNearDistrict.value=dist;uniforms.dcNearEdge.value=pol;if(current){current.textures.forEach(t=>t.dispose());current=null;}}
 async function request(p){if((p?.id||null)===wanted)return;wanted=p?.id||null;const seq=++token;clear();if(!p||failed.has(p.id))return;let textures=[];try{
  const results=await Promise.allSettled(['pol','district','edge'].map(k=>loader.loadAsync(p.paths[k])));textures=results.filter(q=>q.status==='fulfilled').map(q=>q.value);
  if(results.some(q=>q.status==='rejected')||textures.some(t=>t.image.width!==p.size||t.image.height!==p.size))throw Error('局部区划图层不完整');
  if(seq!==token){textures.forEach(t=>t.dispose());return;}
  for(let i=0;i<3;i++){const t=textures[i];t.encoding=T.LinearEncoding;t.minFilter=t.magFilter=i===2?T.LinearFilter:T.NearestFilter;t.generateMipmaps=false;t.anisotropy=1;t.needsUpdate=true;}
  current={p,textures};uniforms.dcNearPol.value=textures[0];uniforms.dcNearDistrict.value=textures[1];uniforms.dcNearEdge.value=textures[2];uniforms.dcNearRect.value.set(...p.uv);uniforms.dcNearSize.value=p.size;uniforms.dcNearOn.value=1;redraw();
 }catch(e){textures.forEach(t=>t.dispose());if(seq===token){failed.add(p.id);clear();redraw();console.warn('精细区划加载失败，保留大陆底稿',e);}}}
 return {meta,enableDetail(manifest,notify){patches=manifest?.patches||[];redraw=notify||(()=>{});},updateDetail(mode,x,z,span,ratio,pitch){return request(['political','administration'].includes(mode)?selectPatch(patches,x,z,span,ratio,pitch):null);},detailStatus(){return current?current.p.id:wanted?'读取或回退':null;},detailLabels(){return current?.p.labels||[];},set(mode,span){uniforms.dcPoliticalMode.value=Math.max(0,modes.indexOf(mode));uniforms.dcPoliticalTint.value=politicalTint(mode,span);uniforms.dcAdminWeight.value=Art.weights(span).borders;uniforms.dcZoneMix.value=Art.weights(span).zoneMix;uniforms.dcRegionLevel.value=level(span)==='l1'?1:level(span)==='l2'?2:3;},pick(u,v,span){if(u<0||u>=1||v<0||v>=1)return null;if(current){const q=patchUV(current.p,u,v);if(q.every(x=>x>=0&&x<1))return describe(meta,pixel(current.textures[0],...q),pixel(current.textures[1],...q),span);}return describe(meta,pixel(pol,u,v),pixel(dist,u,v),span);}};
}
return {politicalTint,modes,level,decode,describe,selectPatch,patchUV,create,header,body};});
